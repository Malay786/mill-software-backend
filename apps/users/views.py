from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import User
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    PasswordChangeSerializer, UserListSerializer, UserProfileSerializer,
    CustomTokenObtainPairSerializer
)


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for User CRUD operations.
    Provides create, read, update, delete operations for users.
    """
    queryset = User.objects.all()
    lookup_field = 'user_id'
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['role', 'is_active']
    search_fields = ['name', 'email', 'phone']
    ordering_fields = ['name', 'email', 'created_at', 'role']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """
        Return the appropriate serializer class based on the action.
        """
        if self.action == 'create':
            return UserCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        elif self.action == 'list':
            return UserListSerializer
        elif self.action == 'change_password':
            return PasswordChangeSerializer
        return UserSerializer
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action == 'create':
            # Only admins can create users
            permission_classes = [permissions.IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            # Only admins can update/delete users, or users can update themselves
            permission_classes = [permissions.IsAuthenticated]
        elif self.action == 'list':
            # Only admins can list all users
            permission_classes = [permissions.IsAuthenticated]
        elif self.action == 'profile':
            # Any authenticated user can access their profile
            permission_classes = [permissions.IsAuthenticated]
        else:
            # List and retrieve require authentication
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def list(self, request, *args, **kwargs):
        """
        List users - only admins can see all users.
        """
        # Only admins can list all users
        if not request.user.is_admin:
            return Response(
                {"detail": "Only administrators can view all users."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().list(request, *args, **kwargs)
    
    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve specific user - only admins can access individual user details.
        """
        # Only admins can retrieve individual user details
        if not request.user.is_admin:
            return Response(
                {"detail": "Only administrators can view individual user details."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().retrieve(request, *args, **kwargs)
    
    @action(detail=False, methods=['get'], url_path='profile')
    def profile(self, request):
        """
        Get current user's profile based on JWT token.
        """
        serializer = UserProfileSerializer(request.user)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def create(self, request, *args, **kwargs):
        """
        Create a new user with custom response format.
        """
        # Only admins can create users
        if not request.user.is_admin:
            return Response(
                {"detail": "Only administrators can create users."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "success": True,
                "message": "User created successfully",
                "data": UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def perform_create(self, serializer):
        """
        Save the user instance with additional business logic.
        """
        # Only admins can create users
        if not self.request.user.is_admin:
            self.permission_denied(
                self.request,
                message="Only administrators can create users."
            )
        serializer.save()
    
    def perform_update(self, serializer):
        """
        Save the user instance with update validation.
        """
        # Only admins can update users
        if not self.request.user.is_admin:
            self.permission_denied(
                self.request,
                message="Only administrators can update users."
            )
        serializer.save()
    
    def perform_destroy(self, instance):
        """
        Handle user deletion with business logic.
        """
        # Only admins can delete users, and they can't delete themselves
        if not self.request.user.is_admin:
            self.permission_denied(
                self.request,
                message="Only administrators can delete users."
            )
        
        if instance.user_id == self.request.user.user_id:
            self.permission_denied(
                self.request,
                message="You cannot delete your own account."
            )
        
        # Soft delete - deactivate instead of actual deletion
        instance.is_active = False
        instance.save()
    
    @action(detail=True, methods=['post'], url_path='change-password')
    def change_password(self, request, user_id=None):
        """
        Change password for a specific user.
        """
        user = self.get_object()
        
        # Users can only change their own password, admins can change anyone's
        if not request.user.is_admin and user.user_id != request.user.user_id:
            return Response(
                {"detail": "You can only change your own password."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            # For admins changing other users' passwords, skip old password validation
            if request.user.is_admin and user.user_id != request.user.user_id:
                user.set_password(serializer.validated_data['new_password'])
                user.save()
            else:
                user.set_password(serializer.validated_data['new_password'])
                user.save()
            
            return Response(
                {"detail": "Password changed successfully."},
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], url_path='activate')
    def activate_user(self, request, user_id=None):
        """
        Activate a deactivated user account.
        """
        if not request.user.is_admin:
            return Response(
                {"detail": "Only administrators can activate users."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        user.is_active = True
        user.save()
        
        return Response(
            {"detail": "User activated successfully."},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'], url_path='deactivate')
    def deactivate_user(self, request, user_id=None):
        """
        Deactivate a user account.
        """
        if not request.user.is_admin:
            return Response(
                {"detail": "Only administrators can deactivate users."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        
        if user.user_id == request.user.user_id:
            return Response(
                {"detail": "You cannot deactivate your own account."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.is_active = False
        user.save()
        
        return Response(
            {"detail": "User deactivated successfully."},
            status=status.HTTP_200_OK
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom login view that includes user role in the response.
    """
    serializer_class = CustomTokenObtainPairSerializer 