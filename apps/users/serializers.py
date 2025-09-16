from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from decimal import Decimal
from .models import User, Broker


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model - used for listing and retrieving users.
    """
    
    class Meta:
        model = User
        fields = [
            'user_id', 'name', 'email', 'phone', 'role', 
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user_id', 'created_at', 'updated_at']


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for User profile - includes role for profile display.
    """
    
    class Meta:
        model = User
        fields = [
            'user_id', 'name', 'email', 'phone', 'role',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user_id', 'role', 'created_at', 'updated_at']


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new users.
    Includes password validation and role assignment.
    """
    password = serializers.CharField(
        write_only=True,
        required=True,
        help_text="User password"
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        help_text="Password confirmation"
    )
    
    class Meta:
        model = User
        fields = [
            'name', 'email', 'phone', 'role', 
            'password', 'password_confirm', 'is_active'
        ]
    
    def validate(self, attrs):
        """
        Validate password confirmation and password strength.
        """
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {"password_confirm": "Password fields didn't match."}
            )
        
        # Validate password strength
        try:
            validate_password(attrs['password'])
        except ValidationError as e:
            raise serializers.ValidationError({"password": e.messages})
        
        # Remove password_confirm as it's not needed for creation
        attrs.pop('password_confirm', None)
        return attrs
    
    def validate_email(self, value):
        """
        Validate email uniqueness.
        """
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def create(self, validated_data):
        """
        Create and return a new User instance with encrypted password.
        """
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        
        # Create broker record if user role is BROKER
        if user.role == User.UserRole.BROKER:
            Broker.objects.create(
                user=user,
                name=user.name,
                cd1_percentage=Decimal('0.00'),  # Default CD1 percentage
                dalali_factor=Decimal('6.00')    # Default dalali factor
            )
        
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating existing users.
    Password updates are handled separately.
    """

    class Meta:
        model = User
        fields = ['name', 'email', 'phone', 'role', 'is_active']

    def validate_email(self, value):
        """
        Validate email uniqueness for updates.
        """
        user = self.instance
        if User.objects.filter(email=value).exclude(user_id=user.user_id).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def update(self, instance, validated_data):
        """
        Update user instance and sync name with associated broker if exists.
        """
        # Check if name is being updated and user is a broker
        if 'name' in validated_data and instance.role == User.UserRole.BROKER:
            new_name = validated_data['name']
            # Update the associated broker's name as well
            try:
                broker = Broker.objects.get(user=instance)
                broker.name = new_name
                broker.save()
            except Broker.DoesNotExist:
                # If broker doesn't exist, just continue with user update
                pass

        # Update the user instance
        return super().update(instance, validated_data)


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for changing user passwords.
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    new_password_confirm = serializers.CharField(required=True)
    
    def validate(self, attrs):
        """
        Validate old password and new password confirmation.
        """
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {"new_password_confirm": "New password fields didn't match."}
            )
        
        # Validate new password strength
        try:
            validate_password(attrs['new_password'])
        except ValidationError as e:
            raise serializers.ValidationError({"new_password": e.messages})
        
        return attrs
    
    def validate_old_password(self, value):
        """
        Validate that old password is correct.
        """
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value


class AdminPasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for admin changing user passwords (no old password required).
    """
    new_password = serializers.CharField(required=True)
    new_password_confirm = serializers.CharField(required=True)
    
    def validate(self, attrs):
        """
        Validate new password confirmation.
        """
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {"new_password_confirm": "New password fields didn't match."}
            )
        
        # Validate new password strength
        try:
            validate_password(attrs['new_password'])
        except ValidationError as e:
            raise serializers.ValidationError({"new_password": e.messages})
        
        return attrs


class UserListSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for user listings with essential information only.
    """
    
    class Meta:
        model = User
        fields = ['user_id', 'name', 'email', 'phone', 'role', 'is_active', 'created_at'] 


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom token serializer that includes user role in the response.
    """
    
    def validate(self, attrs):
        """
        Validate credentials and return tokens with additional user info.
        """
        # Call the parent validate method to get the default token response
        data = super().validate(attrs)
        
        # Add user information to the response
        user = self.user
        data.update({
            'user_id': str(user.user_id),
            'name': user.name,
            'email': user.email,
            'role': user.role,
            'is_active': user.is_active,
        })
        
        return data


class BrokerSerializer(serializers.ModelSerializer):
    """
    Serializer for Broker model.
    """
    
    class Meta:
        model = Broker
        fields = [
            'broker_id', 'user', 'name', 'cd1_percentage', 'dalali_factor',
            'bank_commission_factor', 'created_at', 'updated_at'
        ]
        read_only_fields = ['broker_id', 'created_at', 'updated_at']


class BrokerCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating Broker records.
    """
    
    class Meta:
        model = Broker
        fields = ['name', 'cd1_percentage', 'dalali_factor', 'bank_commission_factor']


class BrokerUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating Broker records.
    """

    class Meta:
        model = Broker
        fields = ['name', 'cd1_percentage', 'dalali_factor', 'bank_commission_factor']

    def update(self, instance, validated_data):
        """
        Update broker instance and sync name with associated user.
        """
        # Check if name is being updated
        if 'name' in validated_data:
            new_name = validated_data['name']
            # Update the associated user's name as well
            instance.user.name = new_name
            instance.user.save()

        # Update the broker instance
        return super().update(instance, validated_data)


class BrokerListSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for broker listings.
    """
    
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Broker
        fields = ['broker_id', 'name', 'cd1_percentage', 'dalali_factor', 'bank_commission_factor', 'user_email', 'created_at'] 