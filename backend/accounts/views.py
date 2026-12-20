from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import update_last_login
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import ROLE_CUSTOMER
from users.models import Role, UserRole
from users.serializers import UserSummarySerializer

from .emails import send_password_reset_email, send_verification_email
from .models import ActionToken
from .serializers import (
    AuthTokenResponseSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
    build_auth_payload,
)
from .throttles import AuthRateThrottle

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Register a new customer account",
        request=RegisterSerializer,
        responses={201: AuthTokenResponseSerializer},
    )
    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        request_emp = data.pop("request_employee_access", False)
        data.pop("confirm_password", None)
        password = data.pop("password")

        user = User.objects.create_user(
            password=password,
            is_staff=False,
            is_superuser=False,
            is_email_verified=False,
            employee_access_requested=request_emp,
            employee_approval_status="pending" if request_emp else "none",
            **data,
        )

        # Public registration strictly assigns the customer role only.
        customer_role, _ = Role.objects.get_or_create(
            code=ROLE_CUSTOMER,
            defaults={
                "name": "Customer",
                "description": "Places orders and tracks own shipments.",
                "is_system_role": True,
            },
        )
        UserRole.objects.get_or_create(user=user, role=customer_role)

        _, raw_token = ActionToken.issue(
            user=user,
            purpose=ActionToken.Purpose.EMAIL_VERIFY,
            ttl_hours=settings.EMAIL_VERIFICATION_TTL_HOURS,
        )
        send_verification_email(user=user, raw_token=raw_token)

        log_audit_event(
            action="auth.register",
            category=AuditLog.Category.AUTH,
            actor=user,
            resource_type="User",
            resource_id=user.id,
            summary=f"Registered customer account {user.email}",
            metadata={"employee_access_requested": request_emp},
            request=request,
        )

        payload = build_auth_payload(user)
        payload["message"] = (
            "Account created successfully. Please verify your email address."
            + (" Your request for employee access is pending administrator approval." if request_emp else "")
        )
        if settings.EXPOSE_DEV_AUTH_TOKENS:
            payload["dev_verification_token"] = raw_token
        return Response(payload, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Authenticate user and issue JWT tokens",
        request=LoginSerializer,
        responses={200: AuthTokenResponseSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            log_audit_event(
                action="auth.login_failed",
                category=AuditLog.Category.AUTH,
                actor_email=str(request.data.get("email", "")).lower().strip(),
                summary="Failed login attempt",
                request=request,
            )
            return Response(
                {
                    "error": {
                        "code": "authentication_failed",
                        "message": "Invalid email or password.",
                        "details": serializer.errors,
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = serializer.validated_data["user"]
        update_last_login(None, user)
        log_audit_event(
            action="auth.login",
            category=AuditLog.Category.AUTH,
            actor=user,
            resource_type="User",
            resource_id=user.id,
            summary=f"User {user.email} signed in",
            request=request,
        )
        return Response(build_auth_payload(user), status=status.HTTP_200_OK)


class RefreshTokenView(TokenRefreshView):
    permission_classes = [AllowAny]

    @extend_schema(tags=["Authentication"], summary="Rotate refresh token and get new access token")
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Logout and blacklist refresh token",
        request=LogoutSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh_token = serializer.validated_data["refresh"]
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"error": {"code": "invalid_token", "message": "Refresh token is invalid or already revoked.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        log_audit_event(
            action="auth.logout",
            category=AuditLog.Category.AUTH,
            actor=request.user,
            resource_type="User",
            resource_id=request.user.id,
            summary=f"User {request.user.email} signed out",
            request=request,
        )
        return Response({"message": "Successfully signed out."}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Get current authenticated user profile",
        responses={200: UserSummarySerializer},
    )
    def get(self, request):
        user = (
            User.objects.select_related("employee_profile")
            .prefetch_related("user_roles__role__permissions")
            .get(pk=request.user.pk)
        )
        return Response(UserSummarySerializer(user).data)

    @extend_schema(
        tags=["Authentication"],
        summary="Update current authenticated user profile",
        request=ProfileUpdateSerializer,
        responses={200: UserSummarySerializer},
    )
    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_audit_event(
            action="profile.updated",
            category=AuditLog.Category.USER,
            actor=request.user,
            resource_type="User",
            resource_id=request.user.id,
            summary=f"User {request.user.email} updated own profile",
            metadata={"fields": list(serializer.validated_data.keys())},
            request=request,
        )
        request.user.clear_role_cache()
        return Response(UserSummarySerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Change current user's password",
        request=ChangePasswordSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])
        log_audit_event(
            action="auth.password_changed",
            category=AuditLog.Category.AUTH,
            actor=request.user,
            resource_type="User",
            resource_id=request.user.id,
            summary="User changed account password",
            request=request,
        )
        return Response({"message": "Password updated successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Request a password reset token",
        request=ForgotPasswordSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        user = User.objects.filter(email=email, is_active=True).first()

        response_data = {
            "message": "If an active account matches that email, a password reset link has been sent."
        }
        if user:
            _, raw_token = ActionToken.issue(
                user=user,
                purpose=ActionToken.Purpose.PASSWORD_RESET,
                ttl_hours=settings.PASSWORD_RESET_TTL_HOURS,
            )
            send_password_reset_email(user=user, raw_token=raw_token)
            log_audit_event(
                action="auth.password_reset_requested",
                category=AuditLog.Category.AUTH,
                actor_email=email,
                resource_type="User",
                resource_id=user.id,
                summary="Password reset token issued",
                request=request,
            )
            if settings.EXPOSE_DEV_AUTH_TOKENS:
                response_data["dev_reset_token"] = raw_token

        return Response(response_data, status=status.HTTP_200_OK)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Reset password using a single-use reset token",
        request=ResetPasswordSerializer,
        responses={200: dict},
    )
    @transaction.atomic
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = ActionToken.consume(
            raw_token=serializer.validated_data["token"],
            purpose=ActionToken.Purpose.PASSWORD_RESET,
        )
        if not user:
            return Response(
                {"error": {"code": "invalid_token", "message": "Reset token is invalid or has expired.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        log_audit_event(
            action="auth.password_reset_completed",
            category=AuditLog.Category.AUTH,
            actor=user,
            resource_type="User",
            resource_id=user.id,
            summary=f"Password reset completed for {user.email}",
            request=request,
        )
        return Response({"message": "Password has been reset successfully. You may now sign in."})


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Verify account email using a single-use token",
        request=VerifyEmailSerializer,
        responses={200: dict},
    )
    @transaction.atomic
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = ActionToken.consume(
            raw_token=serializer.validated_data["token"],
            purpose=ActionToken.Purpose.EMAIL_VERIFY,
        )
        if not user:
            return Response(
                {"error": {"code": "invalid_token", "message": "Verification token is invalid or has expired.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified", "updated_at"])
        log_audit_event(
            action="auth.email_verified",
            category=AuditLog.Category.AUTH,
            actor=user,
            resource_type="User",
            resource_id=user.id,
            summary=f"Verified email for {user.email}",
            request=request,
        )
        return Response({"message": "Email address verified successfully."})


class ResendVerificationView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Resend email verification token for current user",
        request=None,
        responses={200: dict},
    )
    def post(self, request):
        if request.user.is_email_verified:
            return Response({"message": "Your email address is already verified."})
        _, raw_token = ActionToken.issue(
            user=request.user,
            purpose=ActionToken.Purpose.EMAIL_VERIFY,
            ttl_hours=settings.EMAIL_VERIFICATION_TTL_HOURS,
        )
        send_verification_email(user=request.user, raw_token=raw_token)
        data = {"message": "A new verification token has been sent to your email."}
        if settings.EXPOSE_DEV_AUTH_TOKENS:
            data["dev_verification_token"] = raw_token
        return Response(data)
