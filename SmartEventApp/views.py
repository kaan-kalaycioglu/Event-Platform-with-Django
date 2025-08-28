from datetime import datetime
import json
from django.forms import IntegerField
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.core.files.storage import default_storage
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.urls import reverse
from django.contrib import messages
from django.db.models import Count
from datetime import timedelta
from django.utils.dateformat import DateFormat
from django.conf import settings
from geopy.distance import geodesic
from django.db.models import Sum, IntegerField
from django.db.models.functions import Cast

from SmartEventApp.models import *

# Create your views here.

def index(request):
    # Top 5 events by participant count
    top_events = (
        Event.objects.annotate(participant_count=Count('participant'))
        .filter(IsAdminApproved=True)
        .order_by('-participant_count')[:5]
    )

    # All events
    all_events = Event.objects.filter(IsAdminApproved=True).order_by('-EventDate')

    # All interests
    interests = Interest.objects.all().order_by('InterestName')

    # All users with attributes
    users = UserAttributes.objects.select_related('UserID').all()

    event_participant_totals = dict(
        Event.objects.annotate(total=Count('participant')).values_list('id', 'total')
    )

    return render(request, 'SmartEventApp/index.html', {
        'top_events': top_events,
        'all_events': all_events,
        'event_participant_totals': event_participant_totals,
        'interests': interests,
        'users': users
    })

def login_view(request):
    if request.method == 'POST':
        identifier = request.POST.get('username')
        password = request.POST.get('password')

        if '@' in identifier:
            try:
                user = User.objects.get(email=identifier)
                username = user.username
            except User.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'No account found with this email'})

        else:
            username = identifier

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)

            if not UserAttributes.objects.filter(UserID=user).exists():
                return JsonResponse({'success': True, 'redirect_url': reverse('add_user_attributes')})
            
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'message': 'Invalid username/email or password'})

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('registerPassword')
        confirm_password = request.POST.get('confirmPassword')

        # Basic password confirmation check
        if password != confirm_password:
            return JsonResponse({'success': False, 'message': 'Passwords do not match'})

        # Checking for existing username
        if User.objects.filter(username=username).exists():
            return JsonResponse({'success': False, 'message': 'Username already taken'})

        # Checking for existing email
        if User.objects.filter(email=email).exists():
            return JsonResponse({'success': False, 'message': 'Email already registered'})

        # Creating the new user
        user = User.objects.create_user(username=username, email=email, password=password)

        Points.objects.create(
                    UserID=user,
                    PointAmount=20,
                    Reason="first_participation",
                    Details="Bonus for registering on the platform"
                )

        # Logging the user in
        login(request, user)

        return JsonResponse({'success': True, 'redirect_url': reverse('add_user_attributes')})

    # If not a POST request, return an error message
    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=400)

def logout_view(request):
    logout(request)
    return redirect('home')

def interests(request):
    interests = Interest.objects.all()
    return render(request, 'SmartEventApp/interests.html', {'interests': interests})

@login_required
def community(request):
    # Getting the logged-in user's followings
    followings = Follower.objects.filter(follower=request.user)

    # Mapping follow dates to the followed users
    follow_dates = {f.following.id: f.followed_at for f in followings}

    # Getting events created by the followed users
    events = Event.objects.filter(CreatedBy__in=follow_dates.keys()).order_by('-EventDate', '-EventTime')

    # Attaching follow dates to each event
    for event in events:
        event.followed_at = follow_dates.get(event.CreatedBy.id)

    users = UserAttributes.objects.select_related('UserID').all()

    # Getting the top 10 users by points
    leaderboard_query = (
        Points.objects.values('UserID__username')
        .annotate(total_points=Sum(Cast('PointAmount', output_field=IntegerField())))
        .order_by('-total_points')[:10]
    )

    # Constructing the leaderboard list with user photos
    leaderboard = []
    for user in leaderboard_query:
        attributes = UserAttributes.objects.get(UserID__username=user['UserID__username'])
        leaderboard.append({
            'username': user['UserID__username'],
            'total_points': user['total_points'],
            'user_photo': attributes.UserPhoto.url,
        })

    context = {
        'events': events,
        'users': users,
        'leaderboard': leaderboard,
    }

    return render(request, 'SmartEventApp/community.html', context)

@login_required
def profile(request):
    if not request.user.is_authenticated:
        return redirect('home')
    if request.user.is_superuser:
        users = UserAttributes.objects.select_related('UserID').all()
        events = Event.objects.all()
        return render(request, 'SmartEventApp/profile_admin.html', {'users': users, 'events': events})
    user_attributes = get_object_or_404(UserAttributes, UserID=request.user)
    user_events = Event.objects.filter(CreatedBy=request.user)

    all_interests = Interest.objects.all().order_by('InterestName')
    user_interests = UserInterests.objects.filter(UserID=request.user).order_by('InterestID__InterestName')
    user_interests_ids = user_interests.values_list('InterestID', flat=True)
    user_points = Points.objects.filter(UserID=request.user).order_by('-EarnedAt')
    total_points = int()

    for point in user_points:
        total_points += point.PointAmount

    participating_events = Participant.objects.filter(
        UserID=request.user,
        Status__in=['going', 'thinking']
    ).select_related('EventID')

    followers = Follower.objects.filter(following=request.user).select_related('follower')  # Users who follow the current user
    following = Follower.objects.filter(follower=request.user).select_related('following')  # Users the current user follows
    
    return render(request, 'SmartEventApp/profile.html', {
        'user': request.user,
        'user_attributes': user_attributes,
        'user_events': user_events,
        'participating_events': participating_events,
        'all_interests': all_interests,
        'user_interests': user_interests,
        'user_interests_ids': user_interests_ids,
        'user_points':user_points,
        'total_points': total_points,
        'followers': followers,
        'following': following,
    })

@login_required
def public_profile(request, username):
    # Checking if the logged-in user is trying to view their own profile
    if request.user.username == username:
        return redirect('profile')  # Redirecting to the regular profile view

    # Fetching the user being viewed
    viewed_user = get_object_or_404(User, username=username)
    
    # Fetching only necessary fields from UserAttributes
    user_attributes = UserAttributes.objects.filter(UserID=viewed_user).values(
        'UserFirstName', 
        'UserLastName', 
        'UserPhoto'
    ).first()

    if user_attributes and user_attributes['UserPhoto']:
        user_attributes['UserPhoto'] = settings.MEDIA_URL + user_attributes['UserPhoto']

    # Fetching events created by the viewed user
    user_events = Event.objects.filter(CreatedBy=viewed_user)

    # Fetching events the user is participating in
    participating_events = Participant.objects.filter(
        UserID=viewed_user,
        Status__in=['going', 'thinking']
    ).select_related('EventID')

    # Fetching user's interests
    user_interests = UserInterests.objects.filter(UserID=viewed_user).order_by('InterestID__InterestName')

    user_points = Points.objects.filter(UserID=viewed_user.id).order_by('-EarnedAt')
    total_points = int()

    for point in user_points:
        total_points += point.PointAmount

    # Checking if the logged-in user is already following the viewed user
    is_following = Follower.objects.filter(follower=request.user, following=viewed_user).exists()

    return render(request, 'SmartEventApp/public_profile.html', {
        'viewed_user': viewed_user,
        'user_attributes': user_attributes,
        'user_events': user_events,
        'participating_events': participating_events,
        'user_interests': user_interests,
        'total_points': total_points,
        'is_following': is_following,
    })

@login_required
def profile_settings(request):
    # Getting the current user's attributes
    user_attributes = get_object_or_404(UserAttributes, UserID=request.user)
    user_points = Points.objects.filter(UserID=request.user).order_by('-EarnedAt')
    total_points = int()

    for point in user_points:
        total_points += point.PointAmount

    # Rendering the template with the user's existing attributes for viewing/editing
    return render(request, 'SmartEventApp/profile_settings.html', {
        'user_attributes': user_attributes,
        'user': request.user,
        'user_points':user_points,
        'total_points': total_points
    })

@login_required
def delete_account(request):
    if request.method == 'POST':
        user = request.user
        logout(request)  # Logging the user out before deleting the account
        user.delete()    # Deleting the user account
        messages.success(request, 'Your account has been deleted.')
        return redirect('home')  # Redirecting to the home page after deletion
    
    return render(request, 'SmartEventApp/helpers/confirm_delete.html')

# User Attributes Views
@login_required
def add_user_attributes(request):
    if request.method == 'POST':
        # Getting each required field from POST data
        first_name = request.POST.get('user_name')
        last_name = request.POST.get('user_surname')
        gender = request.POST.get('user_gender')
        date_of_birth_str = request.POST.get('user_date_of_birth')
        telephone_number = request.POST.get('user_telephone_number')
        address_name = request.POST.get('user_address_name')
        address_street = request.POST.get('user_address_street')
        address_city = request.POST.get('user_address_city')
        zip_code = request.POST.get('user_address_zip_code')
        latitude = request.POST.get('user_address_latitude')
        longitude = request.POST.get('user_address_longitude')

        # Parsing date of birth
        try:
            date_of_birth = datetime.strptime(date_of_birth_str, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            messages.error(request, "Invalid date format or missing date. Please use YYYY-MM-DD.")
            return render(request, 'SmartEventApp/user_attributes.html')

        # Checking for existing user attributes
        user_attributes = UserAttributes.objects.filter(UserID=request.user).first()

        if user_attributes is None:
            # If user attribute is absent in database, creating a new UserAttributes instance
            user_attributes = UserAttributes(
                UserID=request.user,
                UserFirstName=first_name,
                UserLastName=last_name,
                UserGender=gender,
                UserDateOfBirth=date_of_birth,
                UserTelephoneNumber=telephone_number,
                UserAddressName=address_name,
                UserAddressStreet=address_street,
                UserAddressCity=address_city,
                UserAddressZipCode=zip_code,
                UserAddressLatitude=latitude,
                UserAddressLongitude=longitude,
                LastLocationLatitude = 0,
                LastLocationLongitude = 0,
            )
        else:
            # If user attribute found, updating the existing record
            user_attributes.UserFirstName = first_name
            user_attributes.UserLastName = last_name
            user_attributes.UserGender = gender
            user_attributes.UserDateOfBirth = date_of_birth
            user_attributes.UserTelephoneNumber = telephone_number
            user_attributes.UserAddressStreet = address_street
            user_attributes.UserAddressCity = address_city
            user_attributes.UserAddressZipCode = zip_code
            user_attributes.UserAddressLatitude = latitude
            user_attributes.UserAddressLongitude = longitude

        # Saving profile photo if provided
        if 'user_photo' in request.FILES:
            user_attributes.UserPhoto = request.FILES['user_photo']

        # Saving the user attributes
        user_attributes.save()
        create_notification(user=request.user, message=f"Congratulations, you have joined our event app, and gained 20 points!")
        create_notification(user=request.user, message=f"Congratulations you have successfully created your profile information!")
        return redirect('profile')

    return render(request, 'SmartEventApp/helpers/user_attributes.html')

@login_required
def edit_user_attributes(request):
    user_attributes = get_object_or_404(UserAttributes, UserID=request.user)
    
    if request.method == 'POST':
        # Updating user information
        user_attributes.UserFirstName = request.POST.get('user_name')
        user_attributes.UserLastName = request.POST.get('user_surname')
        user_attributes.UserGender = request.POST.get('user_gender')
        user_attributes.UserDateOfBirth = request.POST.get('user_date_of_birth')
        user_attributes.UserTelephoneNumber = request.POST.get('user_telephone_number')
        user_attributes.UserAddressName = request.POST.get('user_address_name')
        user_attributes.UserAddressStreet = request.POST.get('user_address_street')
        user_attributes.UserAddressCity = request.POST.get('user_address_city')
        user_attributes.UserAddressZipCode = request.POST.get('user_address_zip_code')
        user_attributes.UserAddressLatitude = request.POST.get('user_address_latitude')
        user_attributes.UserAddressLongitude = request.POST.get('user_address_longitude')
        
        # Updating profile photo if provided
        if 'user_photo' in request.FILES:
            user_attributes.UserPhoto = request.FILES['user_photo']
        
        user_attributes.save()

        create_notification(user=request.user, message=f"Congratulations you have successfully updated your profile information!")
        return redirect('profile_settings')
    
    user_points = Points.objects.filter(UserID=request.user).order_by('-EarnedAt')
    total_points = int()

    for point in user_points:
        total_points += point.PointAmount

    return render(request, 'SmartEventApp/profile_settings_edit.html', {'user_attributes': user_attributes, 'user_points':user_points, 'total_points': total_points})

# Interest Views
@login_required
def add_interest(request):
    if request.method == 'POST':
        interest_name = request.POST.get('interest_name')
        if interest_name:
            interest = Interest.objects.get_or_create(InterestName=interest_name)
            # Adding interest to UserInterests if it doesn't already exist
            UserInterests.objects.get_or_create(UserID=request.user, InterestID=interest)
        return redirect('user_interests', user_id=request.user.id)
    return render(request, 'interests/add_interest.html')

@login_required
def edit_interest(request, interest_id):
    interest = get_object_or_404(Interest, id=interest_id)
    
    if request.method == 'POST':
        new_name = request.POST.get('interest_name')
        if new_name:
            interest.InterestName = new_name
            interest.save()
        return redirect('interest_list')
    
    return render(request, 'interests/edit_interest.html', {'interest': interest})

@login_required
def delete_interest(request, interest_id):
    interest = get_object_or_404(Interest, id=interest_id)
    interest.delete()
    return redirect('interest_list')

@login_required
def add_user_interest(request):
    if request.method == 'POST':
        selected_interest_ids = request.POST.getlist('selected_interests')
        selected_interest_ids = set(map(int, selected_interest_ids))  # Converting to set for easier comparison

        # Getting the user's currently selected interests
        user_interests = UserInterests.objects.filter(UserID=request.user)
        current_interest_ids = set(user_interests.values_list('InterestID', flat=True))

        # Determining interests to add (newly selected)
        interests_to_add = selected_interest_ids - current_interest_ids
        added_interests = []
        for interest_id in interests_to_add:
            interest = get_object_or_404(Interest, id=interest_id)
            UserInterests.objects.create(UserID=request.user, InterestID=interest)
            added_interests.append(interest.InterestName)  # Collecting the names of added interests

        # Determining interests to remove (deselected)
        interests_to_remove = current_interest_ids - selected_interest_ids
        removed_interests = []
        for interest_id in interests_to_remove:
            interest = Interest.objects.get(id=interest_id)
            UserInterests.objects.filter(UserID=request.user, InterestID=interest).delete()
            removed_interests.append(interest.InterestName)  # Collecting the names of removed interests

        # Constructing the notification message
        message_parts = []
        if added_interests:
            message_parts.append(f"Added interests: {', '.join(added_interests)}.")
        if removed_interests:
            message_parts.append(f"Removed interests: {', '.join(removed_interests)}.")

        notification_message = " ".join(message_parts) if message_parts else "No changes to your interests."
        create_notification(user=request.user, message=notification_message)

        return redirect('profile')

@login_required
def delete_user_interest(request, interest_id):
    user_interest = get_object_or_404(UserInterests, UserID=request.user, InterestID=interest_id)
    user_interest.delete()
    return redirect('user_interests', user_id=request.user.id)

# Event Views
@login_required
def events(request):
    query = request.GET.get('search', '')
    selected_interests = request.GET.getlist('interests')
    sort_by = request.GET.get('sort_by', 'EventDate')

    # Fetching only approved events
    events = Event.objects.filter(IsAdminApproved=True)

    # Filtering and sorting
    if query:
        events = events.filter(EventName__icontains=query)
    if selected_interests:
        events = events.filter(eventinterest__InterestID__in=selected_interests).distinct()
    events = events.order_by(sort_by)

    # Serializing events for use in JavaScript
    serialized_events = []
    for event in events:
        participant = Participant.objects.filter(EventID=event, UserID=request.user).first()
        participation_status = participant.Status if participant else "not going"

        serialized_events.append({
            "id": event.id,
            "name": event.EventName,
            "date": event.EventDate.strftime("%Y-%m-%d"),
            "time": event.EventTime.strftime("%H:%M:%S"),
            "photo": event.EventPhoto.url,
            "latitude": event.EventLatitude,
            "longitude": event.EventLongitude,
            "created_by": event.CreatedBy.username,
            "created_at": event.CreatedAt.strftime("%Y-%m-%d | %H:%M:%S"),
            "slug": event.slug,
            "participation_status": participation_status,
        })

    # Getting the logged-in user's location
    if request.user.is_staff:
        user_coordinates = {
            "latitude": 40.7654,
            "longitude": 29.9407,
        }
    else:
        user_attributes = UserAttributes.objects.get(UserID=request.user)
        user_coordinates = {
            "latitude": user_attributes.UserAddressLatitude,
            "longitude": user_attributes.UserAddressLongitude,
        }


    # If it's an AJAX request, returning JSON data
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({"events": serialized_events, "user_coordinates": user_coordinates})

    # Regular request rendering
    interests = Interest.objects.all().order_by('InterestName')
    return render(request, "SmartEventApp/events.html", {
        "events": json.dumps(serialized_events),
        "interests": interests,
        'query': query,
        'selected_interests': selected_interests,
        'sort_by': sort_by,
        'user_coordinates': user_coordinates,
    })

@login_required
def personalized_recommendations(request):
    user_attributes = UserAttributes.objects.get(UserID=request.user)
    user_interests = UserInterests.objects.filter(UserID=request.user).values_list('InterestID', flat=True)
    user_location = (user_attributes.UserAddressLatitude, user_attributes.UserAddressLongitude)

    # Getting IDs of events the user has participated in
    participated_events = Participant.objects.filter(
        UserID=request.user, 
        Status__in=['thinking', 'going']
    ).select_related('EventID')

    participated_event_ids = list(participated_events.values_list('EventID', flat=True))

    # Fetching events that user not already have participated in
    events = Event.objects.filter(IsAdminApproved=True).exclude(id__in=participated_event_ids)

    recommendations = []

    for event in events:
        event_location = (event.EventLatitude, event.EventLongitude)
        distance = geodesic(user_location, event_location).km

        # Getting event interests
        event_interests = EventInterest.objects.filter(EventID=event).select_related('InterestID')
        event_interest_ids = [ei.InterestID.id for ei in event_interests]
        common_interests = [
            ei.InterestID.InterestName for ei in event_interests if ei.InterestID.id in user_interests
        ]

        # Only recommending if there's an interest match
        if not set(event_interest_ids).intersection(user_interests):
            continue

        # Building recommendation
        recommendations.append({
            "event": event,
            "distance": round(distance, 2),
            "common_interests": common_interests,
            "event_id": event.id,
            "event_date": event.EventDate,
        })

    # Sorting recommendations by distance (closest first)
    recommendations.sort(key=lambda x: x["distance"])

    return render(request, 'SmartEventApp/recommendations.html', {
        "recommendations": recommendations,
    })

@login_required
def event_detail(request, slug):
    # Fetching the event based on the slug
    event = get_object_or_404(Event, slug=slug)
    participant = Participant.objects.filter(EventID=event, UserID=request.user).first()
    participant_status = participant.Status if participant else 'not_going'

    # Fetching all participants of the event that is being viewed
    participants = Participant.objects.filter(EventID=event)

    # Ensuring that only the event creator or an admin can view the event details if it's not approved
    if not event.IsAdminApproved and request.user != event.CreatedBy and not request.user.is_staff:
        return redirect('profile')  # Redirecting to profile if the user is not authorized to view this event
    
    if not request.user.is_superuser or not request.user.is_staff:
        user_attributes = UserAttributes.objects.get(UserID = request.user.id)
    else:
        # For admin or staff viewing event details
        user_attributes = {
            "UserPhoto": "/static/img/default_user_photo.png",
            "latitude": event.EventLatitude,  # Using event's latitude
            "longitude": event.EventLongitude,  # Using event's longitude
        }

    # Fetching top-level comments and prefetching related user attributes
    top_level_comments = (
        event.eventcomment_set
        .filter(ParentID__isnull=True)
        .order_by('-PostedAt')
        .select_related('UserID__userattributes')
    )
    
    # Adding a flag to each comment indicating if the current user has liked it
    for comment in top_level_comments:
        comment.is_liked_by_user = comment.commentlike_set.filter(UserID=request.user).exists()
        
        # Fetching child comments and add the like flag for each child
        child_comments = comment.eventcomment_set.all().select_related('UserID__userattributes')
        for child_comment in child_comments:
            child_comment.is_liked_by_user = child_comment.commentlike_set.filter(UserID=request.user).exists()

        # Attaching child comments to the parent comment for easy access in the template
        comment.child_comments = child_comments

    is_liked = EventLike.objects.filter(EventID=event, UserID=request.user).exists()
    is_favorited = EventFavorite.objects.filter(EventID=event, UserID=request.user).exists()

    # Rendering the event detail page with the event information
    return render(request, 'SmartEventApp/event_detail.html', {
        'event': event,
        'user_attributes': user_attributes,
        'participants': participants,
        'top_level_comments': top_level_comments,
        'participant_status': participant_status,
        "is_liked": is_liked,
        "is_favorited": is_favorited,
    })

@login_required
def add_event(request):
    if request.method == 'POST':
        event_date = request.POST.get('event_date')
        
        # Checking if the user already has an event on the same day
        existing_event = Event.objects.filter(
            CreatedBy=request.user,
            EventDate=event_date
        ).exists()

        if existing_event:
            event = Event.objects.get(
                CreatedBy=request.user,
                EventDate=event_date
            )
            return JsonResponse({
                'success': False,
                'message': f'You already have an event on this day. It\'s name is `{event.EventName}`. Please choose a different date.'
            })
        
        # Creating the event
        event = Event(
            EventName=request.POST.get('event_name'),
            EventDescription=request.POST.get('event_description'),
            EventPhoto=request.FILES.get('event_photo'),
            EventDate=request.POST.get('event_date'),
            EventTime=request.POST.get('event_time'),
            EventDuration=request.POST.get('event_duration'),
            EventLocationName=request.POST.get('location_name'),
            EventLatitude=request.POST.get('latitude'),
            EventLongitude=request.POST.get('longitude'),
            CreatedBy=request.user
        )
        event.save()

        Points.objects.create(
            UserID=request.user,
            PointAmount=15,  # Standard points for event creation
            Reason="event_creation",
            Details=f"Created event '{event.EventName}'"
        )

        create_notification(user=request.user, message=f"You have successfully created your event, gained 15 points!")

        # Handling related interests
        selected_interests = request.POST.getlist('interests')
        for interest_id in selected_interests:
            interest = get_object_or_404(Interest, id=interest_id)
            EventInterest.objects.create(EventID=event, InterestID=interest)

        return JsonResponse({
            'success': True,
            'redirect_url': reverse('event_detail', args=[event.slug])
        })

    # Passing all interests to the template to choose them to relate with the event
    all_interests = Interest.objects.all().order_by('InterestName')
    return render(request, 'SmartEventApp/helpers/add_event.html', {'all_interests': all_interests})

@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.user != event.CreatedBy and not request.user.is_staff:
        return redirect('profile')
    
    if request.method == 'POST':
        # Updating event details
        event.EventName = request.POST.get('event_name')
        event.EventDescription = request.POST.get('event_description')
        event.EventDate = request.POST.get('event_date')
        event.EventTime = request.POST.get('event_time')
        event.EventDuration = request.POST.get('event_duration')
        event.EventLocationName = request.POST.get('location_name')
        event.EventLatitude = request.POST.get('latitude')
        event.EventLongitude = request.POST.get('longitude')

        # If user updating the event, it needs to get re-approved
        if not request.user.is_superuser:
            event.ApprovedAt = None
            event.ApprovedBy = None
            event.IsAdminApproved = False
        
        event.save()

        # Updating interests
        selected_interest_ids = request.POST.getlist('interests')
        EventInterest.objects.filter(EventID=event).delete()  # Clearing existing interests
        for interest_id in selected_interest_ids:
            interest = get_object_or_404(Interest, id=interest_id)
            EventInterest.objects.create(EventID=event, InterestID=interest)

        return redirect('event_detail', slug=event.slug)

    # Get all interests and preselect those related to the event
    all_interests = Interest.objects.all().order_by('InterestName')
    selected_interests = EventInterest.objects.filter(EventID=event).values_list('InterestID', flat=True)

    return render(request, 'SmartEventApp/helpers/edit_event.html', {
        'event': event,
        'all_interests': all_interests,
        'selected_interests': selected_interests,
    })

@login_required
def delete_event(request, event_id):
    event = get_object_or_404(Event, id=event_id, CreatedBy=request.user)
    Points.objects.create(
        UserID=request.user,
        PointAmount=-15,  # Deducting the points awarded for event creation from user
        Reason="event_creation",
        Details=f"Deleted event '{event.EventName}'"
    )
    event.delete()
    return redirect('profile')

@login_required
def join_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    new_status = request.POST.get('status')  # Geting the new event join status from the form submission

    if request.method == 'POST':
        if not event.IsAdminApproved:
            return JsonResponse({'success': False, 'message': 'Event is not approved so you can\'t join it!'})
        
        # Validating the status
        if new_status not in ['thinking', 'going', 'not_going']:
            return JsonResponse({
                'success': False,
                'message': 'Invalid participation status.'
            })

        # Combining EventDate and EventTime directly in the query with a 3 hour forward and backward period
        start_time_window = datetime.combine(event.EventDate, event.EventTime) - timedelta(hours=3)
        end_time_window = datetime.combine(event.EventDate, event.EventTime) + timedelta(hours=3)

        # Using the combined datetime to filter the conflicting participations
        conflicting_participation = Participant.objects.filter(
            UserID=request.user,
            Status='going',  # Only checking for events the user is going to
            EventID__EventDate__range=(start_time_window.date(), end_time_window.date()),
            EventID__EventTime__range=(start_time_window.time(), end_time_window.time())
        ).exclude(EventID=event).first()  # Fetching the first conflicting participation if it exists

        if conflicting_participation:
            conflicting_event = conflicting_participation.EventID  # Getting the conflicting event (first encountered)
            return JsonResponse({
                'success': False,
                'message': f'You are already participating in another event \"{conflicting_event.EventName}\" in date&time window \"{conflicting_event.EventDate} & {conflicting_event.EventTime}\"' +
                ' within 3 hours of this event. You can not join an event that is in a 3 hour window from another event. Ex: if one of the event you are participated in is ' + 
                'in the same day with another event, they need to be 3 hours + event duration long apart from each other in date&time in order for you to participate in it.'
            })


        # Geting or creating participant record
        participant, created = Participant.objects.get_or_create(
            EventID=event,
            UserID=request.user,
            defaults={'Status': new_status, 'ParticipatedAt': datetime.now()}
        )

        if not created:
            # Updating the existing participant's status or delete the participation
            if new_status == 'not_going':
                participant.delete()
                # Deducting points for leaving the event
                points_entry = Points.objects.filter(
                    UserID=request.user,
                    Details__icontains=f"Participated in event '{event.EventName}'"
                ).order_by('-EarnedAt').first()

                deduction_amount = -10
                if points_entry and points_entry.Reason == "first_participation":
                    deduction_amount = -20

                Points.objects.create(
                    UserID=request.user,
                    PointAmount=deduction_amount,
                    Reason="event_participation",
                    Details=f"Left event '{event.EventName}'"
                )
                create_notification(user=request.user, message=f"You have left the event: {event.EventName}")
            else:
                # Updating participation status and timestamp
                participant.Status = new_status
                participant.ParticipatedAt = datetime.now()
                participant.save()
        elif new_status != 'not_going':
            # Awarding points for first-time or repeating participation
            has_participated_before = Participant.objects.filter(
                UserID=request.user
            ).exclude(EventID=event).exists()

            point_amount = 20 if not has_participated_before else 10
            reason = "first_participation" if not has_participated_before else "event_participation"
            Points.objects.create(
                UserID=request.user,
                PointAmount=point_amount,
                Reason=reason,
                Details=f"Participated in event '{event.EventName}'"
            )

            create_notification(user=request.user, message=f"You have joined the event: {event.EventName}")

        # Preparing updated participants list for the response
        participants = [
            {
                'username': p.UserID.username,
                'photo_url': p.UserID.userattributes.UserPhoto.url if p.UserID.userattributes.UserPhoto else '/path/to/default-image.jpg',
                'status_display': p.get_Status_display(),
                'participated_at': DateFormat(p.ParticipatedAt).format('Y-m-d H:i'),
            }
            for p in Participant.objects.filter(EventID=event)
        ]

        return JsonResponse({
            'success': True,
            'participants': participants
        })

    return JsonResponse({'success': False,'message': 'Unsupported method!'})

@login_required
def like_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not event.IsAdminApproved:
        return JsonResponse({'success': False, 'message': 'Event is not approved so you can\'t like it!'})

    like, created = EventLike.objects.get_or_create(EventID=event, UserID=request.user)
    
    if not created:
        # If already liked, removing the like
        like.delete()
        liked = False
    else:
        liked = True
        create_notification(user=request.user, message=f"You have liked event named '{event.EventName}'!")

    return JsonResponse({'success': True, "liked": liked})

@login_required
def favorite_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not event.IsAdminApproved:
        return JsonResponse({'success': False, 'message': 'Event is not approved so you can\'t favorite it!'})
    
    favorite, created = EventFavorite.objects.get_or_create(EventID=event, UserID=request.user)

    if not created:
        # If already favorited, removing the favorite
        favorite.delete()
        favorited = False
    else:
        favorited = True
        create_notification(user=request.user, message=f"You have favorited event named '{event.EventName}'!")

    return JsonResponse({'success': True, "favorited": favorited})

@login_required
def get_event_likers(request, event_id):
    likes = EventLike.objects.filter(EventID=event_id).select_related('UserID__userattributes')
    likers = [
        {
            "username": like.UserID.username,
            "photo": like.UserID.userattributes.UserPhoto.url,
            "liked_at": like.LikedAt.strftime("%Y-%m-%d %H:%M:%S"),
        }
        for like in likes
    ]
    return JsonResponse({"likers": likers})

@login_required
def get_event_favoriters(request, event_id):
    favorites = EventFavorite.objects.filter(EventID=event_id).select_related('UserID__userattributes')
    favoriters = [
        {
            "username": favorite.UserID.username,
            "photo": favorite.UserID.userattributes.UserPhoto.url,
            "favorited_at": favorite.FavoritedAt.strftime("%Y-%m-%d %H:%M:%S"),
        }
        for favorite in favorites
    ]
    return JsonResponse({"favoriters": favoriters})

# Comment Views
@login_required
@require_POST
def add_comment(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    comment_text = request.POST.get('comment') or request.POST.get('reply')

    if not comment_text:  # Validating that comment text is not empty
        return JsonResponse({'success': False, 'message': 'Comment text cannot be empty.'}, status=400)
    
    parent_comment_id = request.POST.get('parent_id')  # Getting parent ID from POST data
    parent_comment = EventComment.objects.get(id=parent_comment_id) if parent_comment_id else None

    comment = EventComment(
        EventID=event,
        UserID=request.user,
        Comment=comment_text,
        ParentID=parent_comment,
    )
    comment.save()

    # Notifying parent comment's user if the comment is a reply
    if parent_comment and parent_comment.UserID != request.user:
        message = f"{request.user.username} replied to your comment on the event '{event.EventName}'."
        create_notification(parent_comment.UserID, message)

    # Notifying the event creator if the comment is a parent comment
    if not parent_comment and event.CreatedBy.id != request.user:
        message = f"{request.user.username} commented on your event '{event.EventName}'."
        create_notification(event.CreatedBy, message)

    return JsonResponse({'success': True, 'comment_id': comment.id})

@login_required
@require_POST
def edit_comment(request, comment_id):
    comment = get_object_or_404(EventComment, id=comment_id, UserID=request.user)
    new_comment_text = request.POST.get('comment')
    comment.Comment = new_comment_text
    comment.save()
    return JsonResponse({'success': True, 'new_comment': new_comment_text})

@login_required
@require_POST
def delete_comment(request, comment_id):
    comment = get_object_or_404(EventComment, id=comment_id, UserID=request.user)
    comment.delete()
    return JsonResponse({'success': True})

@login_required
@require_POST
def like_comment(request, comment_id):
    comment = get_object_or_404(EventComment, id=comment_id)
    like, created = CommentLike.objects.get_or_create(CommentID=comment, UserID=request.user)
    if not created:
        like.delete()  # Unliking if already liked
    
    # Retrieving all users who liked the comment
    users_who_liked = list(comment.commentlike_set.values_list('UserID__username', flat=True))
    
    return JsonResponse({
        'liked': created,
        'users_who_liked': users_who_liked
    })

@login_required
def get_comment_likers(request, comment_id):
    comment = get_object_or_404(EventComment, id=comment_id)
    likers = comment.commentlike_set.select_related('UserID').all()
    liker_data = [
        {
            "username": liker.UserID.username,
            "photo_url": liker.UserID.userattributes.UserPhoto.url if liker.UserID.userattributes.UserPhoto else "",
            "liked_at": liker.LikedAt.strftime('%Y-%m-%d %H:%M:%S')
        }
        for liker in likers
    ]
    print(liker_data)
    return JsonResponse({"likers": liker_data})

# Notification views
# For adding a notification: create_notification(user=request.user, message=f"")
def create_notification(user, message):
    Notification.objects.create(user=user, message=message)

@login_required
def get_notifications(request):
    if request.user.is_authenticated:
        notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
        unread_count = notifications.filter(read=False).count()
        data = [
            {
                'id': notification.id,
                'message': notification.message,
                'created_at': notification.created_at.strftime('%b %d, %Y %H:%M'),
                'read': notification.read,
            }
            for notification in notifications
        ]
        return JsonResponse({'notifications': data, 'unread_count': unread_count})
    return JsonResponse({'success': False, 'message': 'Unauthorized'})

@login_required
def mark_notification_as_read(request, notification_id):
    if request.user.is_authenticated:
        try:
            notification = Notification.objects.get(id=notification_id, user=request.user)
            notification.read = True
            notification.save()
            return JsonResponse({'success': True})
        except Notification.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Notification not found.'})
    return JsonResponse({'success': False, 'message': 'Unauthorized'})

@login_required
def mark_all_notifications_as_read(request):
    if request.user.is_authenticated:
        Notification.objects.filter(user=request.user, read=False).update(read=True)
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'message': 'Unauthorized'})

@login_required
@csrf_exempt
def delete_notification(request, notification_id):
    if request.user.is_authenticated:
        try:
            notification = Notification.objects.get(id=notification_id, user=request.user)
            notification.delete()
            return JsonResponse({'success': True})
        except Notification.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Notification not found.'})
    return JsonResponse({'success': False, 'message': 'Unauthorized'})

# User follower-following views
@require_POST
@login_required
def follow_user(request, user_id):
    target_user = get_object_or_404(User, id=user_id)

    if target_user == request.user:
        return JsonResponse({"status": "error", "message": "You cannot follow yourself."}, status=400)

    # Checking if already following
    existing_relationship = Follower.objects.filter(follower=request.user, following=target_user)

    if existing_relationship.exists():
        # Unfollowing
        existing_relationship.delete()
        follower_count = Follower.objects.filter(following=target_user).count()
        following_count = Follower.objects.filter(follower=request.user).count()
        return JsonResponse({
            "status": "unfollowed",
            "follower_count": follower_count,
            "following_count": following_count,
        })

    # Following
    Follower.objects.create(follower=request.user, following=target_user)
    follower_count = Follower.objects.filter(following=target_user).count()
    following_count = Follower.objects.filter(follower=request.user).count()
    
    create_notification(user=target_user, message=f"{request.user} started to follow you!")

    return JsonResponse({
        "status": "followed",
        "follower_count": follower_count,
        "following_count": following_count,
    })

@login_required
def followers_list(request, user_id):
    user = get_object_or_404(User, id=user_id)
    followers = Follower.objects.filter(following=user).select_related('follower')

    data = [
        {
            "id": follower.follower.id,
            "username": follower.follower.username,
            "photo_url": (
                follower.follower.userattributes.UserPhoto.url
                if hasattr(follower.follower, 'userattributes') and follower.follower.userattributes.UserPhoto else None
            ),
            "followed_at": follower.followed_at.strftime('%Y-%m-%d %H:%M:%S'),
            "profile_url": reverse('public_profile', args=[follower.follower.username]),
        }
        for follower in followers
    ]
    return JsonResponse({"followers": data})

@login_required
def following_list(request, user_id):
    user = get_object_or_404(User, id=user_id)
    followings = Follower.objects.filter(follower=user).select_related('following')

    data = [
        {
            "id": following_user.following.id,
            "username": following_user.following.username,
            "photo_url": (
                following_user.following.userattributes.UserPhoto.url
                if hasattr(following_user.following, 'userattributes') and following_user.following.userattributes.UserPhoto else None
            ),
            "followed_at": following_user.followed_at.strftime('%Y-%m-%d %H:%M:%S'),
            "profile_url": reverse('public_profile', args=[following_user.following.username]),
        }
        for following_user in followings
    ]
    return JsonResponse({"following": data})

# Helper views for admin
@login_required
def fetch_dashboard_data(request):
    # Checking if the user is an admin
    if not request.user.is_staff:
        return JsonResponse({'error': 'Access denied'}, status=403)

    # Fetching the required data
    number_of_users = User.objects.count()
    number_of_events = Event.objects.count()
    events_waiting_approval = Event.objects.filter(IsAdminApproved=False).count()
    total_number_of_interests = Interest.objects.count()

    # Calculating the percentage of events waiting for approval
    if number_of_events > 0:
        events_waiting_approval_percentage = (events_waiting_approval / number_of_events) * 100
    else:
        events_waiting_approval_percentage = 0

    # Returning the data as a JSON response
    data = {
        'number_of_users': number_of_users,
        'number_of_events': number_of_events,
        'events_waiting_approval': events_waiting_approval,
        'events_waiting_approval_percentage': events_waiting_approval_percentage,
        'total_number_of_interests': total_number_of_interests
    }
    
    return JsonResponse(data)

@login_required
def add_interest(request):
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)

    if request.method == 'POST':
        interest_name = request.POST.get('interest_name')
        interest_description = request.POST.get('interest_description')
        interest_photo = request.FILES.get('interest_photo')

        if interest_name and interest_description:
            interest = Interest.objects.create(
                InterestName=interest_name,
                InterestDescription=interest_description,
                InterestPhoto=interest_photo,
                CreatedBy=request.user
            )
            updated_interest_count = Interest.objects.count()
            return JsonResponse({'success': True, 'updated_interest_count': updated_interest_count})
        else:
            return JsonResponse({'success': False, 'message': 'Invalid data'})

    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=400)

@login_required
def list_interests(request):
    interests = Interest.objects.all().order_by('InterestName')
    data = [
        {
            'id': interest.id,
            'name': interest.InterestName,
            'description': interest.InterestDescription,
            'photo': interest.InterestPhoto.url if interest.InterestPhoto else None
        }
        for interest in interests
    ]
    return JsonResponse(data, safe=False)

@login_required
def get_interest_details(request, interest_id):
    interest = get_object_or_404(Interest, id=interest_id)
    data = {
        'id': interest.id,
        'name': interest.InterestName,
        'description': interest.InterestDescription,
        'photo': interest.InterestPhoto.url if interest.InterestPhoto else None
    }
    return JsonResponse(data)

@login_required
@require_POST
def update_interest(request, interest_id):
    interest = get_object_or_404(Interest, id=interest_id)
    interest.InterestName = request.POST.get('interest_name')
    interest.InterestDescription = request.POST.get('interest_description')

    # Handling new photo upload if present
    if 'interest_photo' in request.FILES:
        # Checking if there is an old photo and delete it
        if interest.InterestPhoto:
            # Deleting the old image file
            if default_storage.exists(interest.InterestPhoto.name):
                default_storage.delete(interest.InterestPhoto.name)

        # Setting the new photo
        interest.InterestPhoto = request.FILES['interest_photo']
    
    interest.save()
    return JsonResponse({'success': True})

@login_required
@require_POST
def delete_interest(request, interest_id):
    interest = get_object_or_404(Interest, id=interest_id)
    interest.delete()
    updated_interest_count = Interest.objects.count()
    return JsonResponse({'success': True, 'updated_interest_count': updated_interest_count})

@login_required
@require_POST
def approve_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Forbidden'}, status=403)
    
    # Toggling the approval state
    event.IsAdminApproved = not event.IsAdminApproved
    if event.IsAdminApproved:
        event.ApprovedBy = request.user
        event.ApprovedAt = datetime.now()
    else:
        event.ApprovedBy = None
        event.ApprovedAt = None
    
    event.save()
    
    return JsonResponse({
        'success': True,
        'is_approved': event.IsAdminApproved,
    })

@require_POST
@login_required
def ban_user(request, user_id):
    if request.user.is_staff:
        user = get_object_or_404(User, id=user_id)
        user.is_active = False  # Seting is_active to False to ban the user
        user.save()
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)

@require_POST
@login_required
def unban_user(request, user_id):
    if request.user.is_staff:
        user = get_object_or_404(User, id=user_id)
        user.is_active = True  # Setting is_active to True to unban the user
        user.save()
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)

@login_required
def view_user_profile(request, user_id):
    user_attributes = get_object_or_404(UserAttributes, UserID=user_id)
    return render(request, 'SmartEventApp/user_profile.html', {'user': user_attributes})

@login_required
def get_event_details(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    data = {
        'id': event.id,
        'name': event.EventName,
        'description': event.EventDescription,
        'date': event.EventDate,
        'time': event.EventTime,
        'location': event.EventLocationName,
        'latitude': event.EventLatitude,
        'longitude': event.EventLongitude,
    }
    return JsonResponse(data)

@require_POST
@login_required
def delete_user(request, user_id):
    if request.user.is_staff:  # Ensuring only admins can delete users
        user = get_object_or_404(User, id=user_id)
        user.delete()
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)

@login_required
@require_POST
def add_points(request):
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)

    user_id = request.POST.get('user_id')
    points_amount = request.POST.get('points_amount')
    points_reason = request.POST.get('points_reason')
    points_details = request.POST.get('points_details')

    try:
        user = get_object_or_404(User, id=user_id)
        Points.objects.create(
            UserID=user,
            PointAmount=int(points_amount),
            Reason=points_reason,
            Details=points_details,
        )
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)
