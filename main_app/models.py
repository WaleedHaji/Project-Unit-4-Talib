from django.db import models
from django.contrib.auth.models import User
from datetime import date
from django_countries.fields import CountryField

# Profile
class Profile(models.Model):

    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    email_verified = models.BooleanField(default=False)
    
    gender = models.CharField(
        max_length=1,
        choices=GENDER_CHOICES,
        blank=True,
        null=True
    )

    birth_date = models.DateField(
        blank=True,
        null=True
    )

    @property
    def age(self):
        if not self.birth_date:
            return None

        today = date.today()

        return (
            today.year - self.birth_date.year
            - ((today.month, today.day) <
               (self.birth_date.month, self.birth_date.day))
        )

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    def get_default_picture(self):

        if self.age is None or not self.gender:
            return 'default_profiles/default.jpg'

        if self.age < 18:
            age_group = 'child'
        elif self.age < 60:
            age_group = 'adult'
        else:
            age_group = 'senior'

        gender = 'male' if self.gender == 'M' else 'female'

        return f'default_profiles/{age_group}_{gender}.jpg'

    @property
    def display_picture(self):

        if self.profile_picture:
            return self.profile_picture.url

        return f'/media/{self.get_default_picture()}'

    country = CountryField(
        blank=True,
        null=True
    )

    is_complete = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username


# -----------------------------------------------
# Learning Level

class LearningLevel(models.Model):
    name = models.CharField (max_length = 100, unique = True)
    description = models.TextField()
    sequence = models.PositiveIntegerField (unique = True)
    is_active = models.BooleanField (default = True)
    created_at = models.DateTimeField (auto_now_add = True)
    updated_at = models.DateTimeField (auto_now = True)

    class Meta:
        ordering = ['sequence']
        verbose_name = "Learning Level"
        verbose_name_plural = "Learning Levels"

    def __str__(self):
        return self.name

# -----------------------------------------------
# Programmes

class Programme(models.Model):
    learning_level = models.ForeignKey(
        LearningLevel,
        on_delete = models.PROTECT,
        related_name = 'programmes'
    )

    name = models.CharField (max_length=100)

    description = models.TextField()

    sequence = models.PositiveIntegerField()

    is_active = models.BooleanField (default = True)

    create_at = models.DateTimeField (auto_now_add = True)

    updated_at = models.DateTimeField (auto_now = True)


    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields=['learning_level', 'sequence'],
                name='unique_programme_sequence_per_level'
            )
        ]

    def __str__(self):
        return self.name

# -----------------------------------------------
# Programme Prerequisites

class ProgrammePrerequisite(models.Model):

    programme = models.ForeignKey(
        Programme,
        on_delete = models.CASCADE,
        related_name = 'prerequisites'
    )

    prerequisite_programme = models.ForeignKey(
        Programme,
        on_delete = models.CASCADE,
        related_name = 'required_for'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ['programme', 'prerequisite_programme'],
                name = 'unique_programme_prerequisite'
            )
        ]

    def __str__(self):
        return f'{self.prerequisite_programme} required for {self.programme}'
    
# -----------------------------------------------
# Subjects

class Subject(models.Model):

    programme = models.ForeignKey(
        Programme,
        on_delete = models.CASCADE,
        related_name = 'subjects'
    )

    name = models.CharField (max_length = 200)

    description = models.TextField (blank = True)

    sequence = models.PositiveIntegerField()

    is_required = models.BooleanField (default = True)

    is_active = models.BooleanField (default = True)

    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields = ['programme', 'sequence'],
                name = 'unique_subject_sequence_per_programme'
            )
        ]

    def __str__(self):
        return self.name

# -----------------------------------------------
# Modules

class Module(models.Model):

    subject = models.ForeignKey(
        Subject,
        on_delete = models.CASCADE,
        related_name = 'modules'
    )

    name = models.CharField (max_length = 200)

    description = models.TextField (blank = True)

    sequence = models.PositiveIntegerField()

    is_required = models.BooleanField (default = True)

    is_active = models.BooleanField (default = True)

    class Meta:

        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint (
                fields = ['subject', 'sequence'],
                name = 'unique_module_sequence_per_subject'
            )
        ]

    def __str__(self):
        return self.name


# -----------------------------------------------
# Lessons

class Lesson(models.Model):

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name='lessons'
    )

    name = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    content = models.TextField(blank=True)

    sequence = models.PositiveIntegerField()

    is_required = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields=['module', 'sequence'],
                name='unique_lesson_sequence_per_module'
            )
        ]

    def __str__(self):
        return self.name