from django.contrib import admin
from django.forms.models import BaseInlineFormSet
from django.core.exceptions import ValidationError
from .models import Profile
from .models import (
    LearningLevel,
    Programme,
    ProgrammePrerequisite,
    Subject,
    Module,
    Lesson,
    LessonContentBlock,
    Question,
    AnswerOption,
    Assessment,
    AssessmentQuestion,
    AssessmentAttempt,
    AssessmentResponse,
    LessonAttempt,
    LessonAttemptBlockState,
    LessonResponse,
)

# Register your models here.

admin.site.register(Profile)

# -------------------------------------------------

@admin.register(LearningLevel)
class LearningLevelAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'sequence',
        'is_active',
        'created_at',
    )

    list_filter = ('is_active',)

    search_fields = ('name', 'description')

    ordering = ('sequence',)

# --------------------------------------------------------

class ModuleInline(admin.TabularInline):
    model = Module
    extra = 1
    fields = (
        'name',
        'description',
        'sequence',
        'is_required',
        'is_active',
    )


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'programme',
        'sequence',
        'is_required',
        'is_active',
    )

    list_filter = (
        'programme',
        'is_required',
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )

    ordering = (
        'programme',
        'sequence',
    )

    inlines = [ModuleInline]

# --------------------------------------------------------

class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = (
        'name',
        'description',
        'sequence',
        'is_required',
        'is_active',
    )

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'subject',
        'sequence',
        'is_required',
        'is_active',
    )

    list_filter = (
        'subject',
        'is_required',
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )

    ordering = (
        'subject',
        'sequence',
    )

    inlines = [LessonInline]

# --------------------------------------------------------

class LessonContentBlockInline(admin.TabularInline):
    model = LessonContentBlock
    extra = 1
    fields = (
        'block_type',
        'sequence',
        'text_content',
        'media_file',
        'media_url',
        'question',
        'is_required',
    )

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'module',
        'sequence',
        'is_required',
        'is_active',
    )

    list_filter = (
        'module',
        'is_required',
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )

    ordering = (
        'module',
        'sequence',
    )

    inlines = [LessonContentBlockInline]


# --------------------------------------------------------

class AnswerOptionInlineFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        options = []

        for form in self.forms:
            if not hasattr(form, 'cleaned_data'):
                continue

            data = form.cleaned_data

            if data.get('DELETE', False):
                continue

            option_text = data.get('option_text', '').strip()

            if option_text:
                options.append(data)

        if len(options) < 2:
            raise ValidationError(
                'Each question must have at least two answer options.'
            )

        correct_answers = [
            option for option in options
            if option.get('is_correct')
        ]

        if len(correct_answers) != 1:
            raise ValidationError(
                'Each question must have exactly one correct answer.'
            )

        texts = [
            option['option_text'].strip().casefold()
            for option in options
        ]

        if len(texts) != len(set(texts)):
            raise ValidationError(
                'Duplicate answer options are not allowed.'
            )


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    formset = AnswerOptionInlineFormSet
    extra = 2
    fields = (
        'option_text',
        'sequence',
        'is_correct',
    )

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):

    list_display = (
        'question_text',
        'created_at',
    )

    search_fields = (
        'question_text',
        'explanation',
    )

    ordering = (
        '-created_at',
    )

    inlines = [AnswerOptionInline]

# --------------------------------------------------------

class AssessmentQuestionInlineFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        questions = []

        for form in self.forms:
            if not hasattr(form, 'cleaned_data'):
                continue

            data = form.cleaned_data

            if data.get('DELETE', False):
                continue

            if data.get('question'):
                questions.append(data)

        if not questions:
            raise ValidationError(
                'An assessment must contain at least one question.'
            )


class AssessmentQuestionInline(admin.TabularInline):
    model = AssessmentQuestion
    formset = AssessmentQuestionInlineFormSet
    extra = 1
    fields = (
        'question',
        'sequence',
        'points',
    )

@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'purpose',
        'module',
        'subject',
        'programme',
        'passing_score',
        'is_active',
    )

    list_filter = (
        'purpose',
        'is_active',
    )

    search_fields = (
        'name',
    )

    ordering = (
        'name',
    )

    inlines = [AssessmentQuestionInline]

# --------------------------------------------------------

class AssessmentResponseInline(admin.TabularInline):
    model = AssessmentResponse
    extra = 0
    can_delete = False

    readonly_fields = (
        'question',
        'selected_option',
        'is_correct',
        'points_awarded',
        'answered_at',
    )

    fields = (
        'question',
        'selected_option',
        'is_correct',
        'points_awarded',
        'answered_at',
    )


@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'assessment',
        'attempt_type',
        'score',
        'is_passed',
        'status',
        'submitted_at',
    )

    inlines = [AssessmentResponseInline]


# --------------------------------------------------------


class LessonAttemptBlockStateInline(admin.TabularInline):
    model = LessonAttemptBlockState
    extra = 0
    can_delete = False

    readonly_fields = (
        'content_block',
        'is_completed',
        'needs_review',
        'review_count',
        'review_order',
        'last_answer_correct',
    )

@admin.register(LessonAttempt)
class LessonAttemptAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'lesson',
        'status',
        'current_phase',
        'started_at',
        'completed_at',
    )

    inlines = [LessonAttemptBlockStateInline]

# --------------------------------------------------------

admin.site.register(Programme)
admin.site.register(ProgrammePrerequisite)
admin.site.register(AnswerOption)
admin.site.register(AssessmentResponse)
admin.site.register(LessonContentBlock)
admin.site.register(AssessmentQuestion)
admin.site.register(LessonAttemptBlockState)
admin.site.register(LessonResponse)
