from django.shortcuts import redirect
from .models import Profile


class ProfileCompletionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
            
        if not request.user.is_authenticated:
            return None

        if request.path.startswith('/admin/'):
            return None

        profile, created = Profile.objects.get_or_create(
            user=request.user
        )
        print("LOGGED IN USER:", request.user.username)
        print("LOGGED IN USER ID:", request.user.id)
        print("PROFILE CREATED:", created)
        
        current_url = request.resolver_match.url_name

        allowed_urls = [
            'home',
            'signup',
            'login',
            'logout',
            'complete_profile',
            'verify_email',
            'email_verification_sent',
            'email_verification_required',
        ]

        if current_url in allowed_urls:
            return None

        if not profile.is_complete:
            print("PROFILE NOT COMPLETE")
            return redirect('complete_profile')

        profile.refresh_from_db()

        print("REQUEST PATH:", request.path)
        print("USER ID:", request.user.id)
        print("PROFILE ID:", profile.id)
        print("EMAIL VERIFIED:", profile.email_verified)

        if not profile.email_verified:
            print("REDIRECTING TO EMAIL VERIFICATION REQUIRED")
            return redirect('email_verification_required')

        print("ACCESS GRANTED")
        return None