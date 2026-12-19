from django.db import models
from django.contrib.auth.models import User
from datetime import date
from django_countries.fields import CountryField
from django.conf import settings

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

    created_at = models.DateTimeField (auto_now_add = True)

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


# -----------------------------------------------
# Assessments

class Assessment(models.Model):

    PURPOSE_CHOICES = [
        ('STANDARD', 'Standard Assessment'),
        ('PLACEMENT', 'Placement Assessment'),
        ('PROMOTION', 'Promotion Assessment'),
    ]

    name = models.CharField(max_length=200)

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='assessments'
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='assessments'
    )

    programme = models.ForeignKey(
        Programme,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='assessments'
    )

    purpose = models.CharField(
        max_length=20,
        choices=PURPOSE_CHOICES,
        default='STANDARD'
    )

    passing_score = models.PositiveSmallIntegerField(default=70)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(module__isnull=False,
                            subject__isnull=True,
                            programme__isnull=True)
                    |
                    models.Q(module__isnull=True,
                            subject__isnull=False,
                            programme__isnull=True)
                    |
                    models.Q(module__isnull=True,
                            subject__isnull=True,
                            programme__isnull=False)
                ),
                name='assessment_has_exactly_one_parent'
            ),
            models.CheckConstraint(
                condition=models.Q(passing_score__lte=100),
                name='assessment_passing_score_max_100'
            ),
        ]

    def __str__(self):
        return self.name


# -----------------------------------------------
# Questions

class Question(models.Model):

    question_text = models.TextField()

    explanation = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.question_text[:100]



# -----------------------------------------------
# Assessment Questions

class AssessmentQuestion(models.Model):

    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.CASCADE,
        related_name='assessment_questions'
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='assessment_questions'
    )

    sequence = models.PositiveIntegerField()

    points = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields=['assessment', 'sequence'],
                name='unique_question_sequence_per_assessment'
            ),
            models.UniqueConstraint(
                fields=['assessment', 'question'],
                name='unique_question_per_assessment'
            )
        ]

    def __str__(self):
        return f'{self.assessment.name} - Question {self.sequence}'


# -----------------------------------------------
# Answers

class AnswerOption(models.Model):

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answer_options'
    )

    option_text = models.CharField(max_length=500)

    is_correct = models.BooleanField(default=False)

    sequence = models.PositiveIntegerField()

    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields=['question', 'sequence'],
                name='unique_answer_sequence_per_question'
            )
        ]

    def __str__(self):
        return self.option_text


# -----------------------------------------------
# Assessment Attempt

class AssessmentAttempt(models.Model):

    ATTEMPT_TYPE_CHOICES = [
        ('PLACEMENT', 'Placement Attempt'),
        ('REGULAR','Regular Attempt'),
    ]

    STATUS_CHOICES = [
        ('IN_PROGRESS','In Progress'),
        ('SUBMITTED','Submitted'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete = models.CASCADE,
        related_name = 'assessment_attempts'
    )

    assessment = models.ForeignKey(
        Assessment,
        on_delete = models.CASCADE,
        related_name = 'attempts'
    )

    attempt_type = models.CharField(
        max_length = 20,
        choices = ATTEMPT_TYPE_CHOICES,
        default= 'REGULAR'
    )

    attempt_number = models.PositiveIntegerField(default=1)

    status = models.CharField(
        max_length = 20,
        choices = STATUS_CHOICES,
        default = 'IN_PROGRESS'
    )

    score = models.DecimalField(
        max_digits = 5,
        decimal_places = 2,
        null = True,
        blank = True
    )

    is_passed = models.BooleanField (default = False)

    started_at = models.DateTimeField(auto_now_add = True)

    submitted_at = models.DateTimeField(
        null= True,
        blank= True
    )

    class Meta:
        ordering = ['-started_at']

        constraints = [
            models.UniqueConstraint(
                fields=['user','assessment'],
                condition = models.Q(attempt_type = 'PLACEMENT'),
                name = 'one_placement_attempt_per_assessment'
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.assessment}'


# -----------------------------------------------
# Assessment Response

class AssessmentResponse(models.Model):

    attempt = models.ForeignKey(
        AssessmentAttempt,
        on_delete= models.CASCADE,
        related_name= 'responses'
    )

    question = models.ForeignKey(
        Question,
        on_delete= models.PROTECT,
        related_name= 'responses'
    )

    selected_option = models.ForeignKey(
        AnswerOption,
        on_delete= models.SET_NULL,
        null= True,
        blank= True,
        related_name= 'selected_responses'
    )

    is_correct = models.BooleanField (default= False)

    answered_at = models.DateTimeField(auto_now_add=True)

    points_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields= ['attempt','question'],
                name= 'one_responses_per_question_per_attempt'
            )
        ]

    def __str__(self):
        return f"{self.attempt} - {self.question}"

# -----------------------------------------------
# Lesson Content Blocks

class LessonContentBlock(models.Model):

    class BlockType(models.TextChoices):
        TEXT = 'TEXT', 'Text'
        IMAGE = 'IMAGE', 'Image'
        VIDEO = 'VIDEO', 'Video'
        QUESTION = 'QUESTION', 'Question'

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='content_blocks'
    )

    block_type = models.CharField(
        max_length=20,
        choices=BlockType.choices
    )

    sequence = models.PositiveIntegerField()

    text_content = models.TextField(
        blank=True
    )

    media_file = models.FileField(
        upload_to='lesson_content/',
        blank=True,
        null=True
    )

    media_url = models.URLField(
        blank=True
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='lesson_content_blocks',
        blank=True,
        null=True
    )

    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ['sequence']

        constraints = [
            models.UniqueConstraint(
                fields=['lesson', 'sequence'],
                name='unique_content_block_sequence_per_lesson'
            )
        ]

    def __str__(self):
        return f'{self.lesson.name} - {self.block_type} ({self.sequence})'



# -----------------------------------------------
# Lesson Attempts

class LessonAttempt(models.Model):

    class Status(models.TextChoices):
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        EXPIRED = 'EXPIRED', 'Expired'

    class Phase(models.TextChoices):
        INITIAL = 'INITIAL', 'Initial Sequence'
        REVIEW = 'REVIEW', 'Review Queue'

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='lesson_attempts'
    )

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.PROTECT,
        related_name='attempts'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IN_PROGRESS
    )

    current_block = models.ForeignKey(
        LessonContentBlock,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='current_attempts'
    )

    current_phase = models.CharField(
        max_length=10,
        choices=Phase.choices,
        default=Phase.INITIAL
    )

    started_at = models.DateTimeField(auto_now_add=True)

    last_activity_at = models.DateTimeField()

    expires_at = models.DateTimeField()

    completed_at = models.DateTimeField(
        blank=True,
        null=True
    )

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.user} - {self.lesson} ({self.status})'



# -----------------------------------------------
# Lesson Attempt Block States

class LessonAttemptBlockState(models.Model):

    attempt = models.ForeignKey(
        LessonAttempt,
        on_delete=models.CASCADE,
        related_name='block_states'
    )

    content_block = models.ForeignKey(
        LessonContentBlock,
        on_delete=models.PROTECT,
        related_name='attempt_states'
    )

    is_completed = models.BooleanField(default=False)

    needs_review = models.BooleanField(default=False)

    review_count = models.PositiveIntegerField(default=0)

    review_order = models.PositiveIntegerField(
        blank=True,
        null=True
    )

    last_answer_correct = models.BooleanField(
        blank=True,
        null=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'content_block'],
                name='unique_block_state_per_attempt'
            )
        ]

    def __str__(self):
        return (
            f'{self.attempt} - '
            f'{self.content_block} '
            f'(Review: {self.needs_review})'
        )



# -----------------------------------------------
# Lesson Responses

class LessonResponse(models.Model):

    attempt = models.ForeignKey(
        LessonAttempt,
        on_delete=models.CASCADE,
        related_name='responses'
    )

    content_block = models.ForeignKey(
        LessonContentBlock,
        on_delete=models.PROTECT,
        related_name='responses'
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='lesson_responses'
    )

    selected_option = models.ForeignKey(
        AnswerOption,
        on_delete=models.PROTECT,
        related_name='lesson_responses'
    )

    is_correct = models.BooleanField()

    response_number = models.PositiveIntegerField()

    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['answered_at', 'id']

        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'content_block', 'response_number'],
                name='unique_lesson_response_number'
            )
        ]

    def __str__(self):
        return (
            f'{self.attempt} - '
            f'{self.question} - '
            f'Response {self.response_number}'
        )
