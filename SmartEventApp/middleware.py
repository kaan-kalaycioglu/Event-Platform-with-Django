from django.shortcuts import redirect
from django.urls import reverse
from SmartEventApp.models import UserAttributes

class EnsureProfileCompleteMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Define the URL for profile completion
        complete_profile_url = reverse('add_user_attributes')

        # Conditions to skip the check:
        # 1. User is not authenticated
        # 2. Request path is the profile completion URL
        # 3. Request path is for logging out (to allow logout even if incomplete profile)
        if not request.user.is_authenticated or \
           request.user.is_superuser or \
           request.path == complete_profile_url or \
           request.path == reverse('logout'):
            return self.get_response(request)

        # Check if the user has completed their profile
        try:
            user_attributes = UserAttributes.objects.get(UserID=request.user)
            required_fields = [
                user_attributes.UserFirstName,
                user_attributes.UserLastName,
                user_attributes.UserGender,
                user_attributes.UserDateOfBirth,
                user_attributes.UserTelephoneNumber,
                user_attributes.UserAddressName,
                user_attributes.UserAddressStreet,
                user_attributes.UserAddressCity,
                user_attributes.UserAddressZipCode,
                user_attributes.UserAddressLatitude,
                user_attributes.UserAddressLongitude
            ]
            # Redirect if any required field is incomplete
            if any(field is None or field == "" for field in required_fields):
                return redirect(complete_profile_url)
        except UserAttributes.DoesNotExist:
            # Redirect if user has no UserAttributes record
            return redirect(complete_profile_url)
        
        # Allow access if profile is complete
        return self.get_response(request)
    
