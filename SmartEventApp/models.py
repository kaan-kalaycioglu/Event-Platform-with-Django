from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify

# Create your models here.

class UserAttributes(models.Model):
    UserID = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userattributes')
    UserFirstName = models.CharField(max_length=50)
    UserLastName = models.CharField(max_length=50)
    UserGender = models.CharField(max_length=15) # male, female, not specified
    UserDateOfBirth = models.DateField()
    UserPhoto = models.ImageField(upload_to='profile_photos/')
    UserTelephoneNumber = models.CharField(max_length=20)

    UserAddressName = models.CharField(max_length=50)
    UserAddressStreet = models.CharField(max_length=100)
    UserAddressCity = models.CharField(max_length=100)
    UserAddressZipCode = models.CharField(max_length=10)
    UserAddressLatitude  = models.FloatField()
    UserAddressLongitude  = models.FloatField()

    LastLocationLatitude = models.FloatField()
    LastLocationLongitude = models.FloatField()

    def __str__(self):
        return f"{self.UserFirstName} {self.UserLastName} ({self.UserID.username})"

class Event(models.Model):
    EventName = models.CharField(max_length=255)
    EventDescription = models.TextField()
    EventPhoto = models.ImageField(upload_to='event_photos/')
    EventDate = models.DateField()
    EventTime = models.TimeField()
    EventDuration = models.IntegerField() # in minutes

    slug = models.SlugField(max_length=255, unique=True, blank=True)

    EventLocationName = models.CharField(max_length=255)
    EventLatitude = models.FloatField()
    EventLongitude = models.FloatField()

    CreatedAt = models.DateTimeField(auto_now_add=True)
    CreatedBy = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_events')
    IsAdminApproved = models.BooleanField(default=False)
    ApprovedAt = models.DateTimeField(null=True, blank=True)
    ApprovedBy = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='approved_events')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.EventName)  # Automatically generate slug
        super(Event, self).save(*args, **kwargs)

    def __str__(self):
        return f"{self.EventName} on {self.EventDate}"

class Participant(models.Model):
    EventID = models.ForeignKey(Event, on_delete=models.CASCADE)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    Status = models.CharField(max_length=20, choices=[('thinking', 'Thinking'), ('going', 'Going'), ('not_going', 'Not Going')], default='thinking')
    ParticipatedAt = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = (("EventID", "UserID"),)  # Ensures a user-event pair is unique

    def __str__(self):
        return f"{self.UserID.username} - {self.get_Status_display()} for {self.EventID.EventName}"

class Interest(models.Model):
    InterestName = models.CharField(max_length=50)
    InterestDescription = models.CharField(max_length=255)
    InterestPhoto = models.ImageField(upload_to='interest_photos/')
    CreatedBy = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.InterestName

class Points(models.Model):
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    PointAmount = models.IntegerField()
    Reason = models.CharField(
        max_length=50,
        choices=[
            ('event_creation', 'Event Creation'),
            ('event_participation', 'Event Participation'),
            ('first_participation', 'First Participation'),
        ],
    )
    Details = models.TextField(null=True, blank=True)
    EarnedAt = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.PointAmount} points for {self.Reason} by {self.UserID.username}"

class UserInterests(models.Model):
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    InterestID = models.ForeignKey(Interest, on_delete=models.CASCADE)

class EventInterest(models.Model):
    EventID = models.ForeignKey(Event, on_delete=models.CASCADE)
    InterestID = models.ForeignKey(Interest, on_delete=models.CASCADE)

class EventComment(models.Model):
    EventID = models.ForeignKey(Event, on_delete=models.CASCADE)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    ParentID = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE)
    Comment = models.TextField()
    PostedAt = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.UserID.username} on {self.EventID.EventName}"

class CommentLike(models.Model):
    CommentID = models.ForeignKey(EventComment, on_delete=models.CASCADE)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    LikedAt = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (("CommentID", "UserID"),)  # Prevents duplicate likes by the same user on the same comment
    
    def __str__(self):
        return f"{self.UserID.username} likes a comment on {self.CommentID.EventID.EventName}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification for {self.user.username}: {self.message[:50]}"

class EventLike(models.Model):
    EventID = models.ForeignKey(Event, on_delete=models.CASCADE)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    LikedAt = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (("EventID", "UserID"),)  # Prevents duplicate likes by the same user on the same event

    def __str__(self):
        return f"{self.UserID.username} likes {self.EventID.EventName}"

class EventFavorite(models.Model):
    EventID = models.ForeignKey(Event, on_delete=models.CASCADE)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE)
    FavoritedAt = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (("EventID", "UserID"),)  # Prevents duplicate favorites by the same user on the same event

    def __str__(self):
        return f"{self.UserID.username} favorited {self.EventID.EventName}"

class Follower(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="following_set")
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name="followers_set")
    followed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("follower", "following")

    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"
