from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render, get_object_or_404
from .forms import ProfileForm
from django.core.mail import EmailMessage
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.urls import reverse
from django.conf import settings 
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User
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


def home(request):
    return render(request, 'home.html')


def signup(request):
    if request.user.is_authenticated:
        return redirect('/dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('complete_profile')
    else:
        form = UserCreationForm()

    return render(request, 'registration/signup.html', {'form': form})

@login_required
def complete_profile(request):
    profile = request.user.profile

    if profile.is_complete:
        return redirect('/dashboard')

    if request.method == 'POST':
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance = profile
        )

        if form.is_valid():
            form.save()

            profile.is_complete = True
            profile.email_verified = False
            profile.save()

            send_verification_email(request.user)

            return redirect('email_verification_sent')
    else:
        form = ProfileForm(
            instance = profile,
            initial = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email
            }
        )

    
    return render(request, 'complete_profile.html', {'form': form})



@login_required
def dashboard(request):
    programmes = Programme.objects.filter(
        is_active=True
    ).select_related(
        'learning_level'
    ).order_by(
        'learning_level__sequence',
        'sequence'
    )

    latest_attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        status='SUBMITTED'
    ).select_related(
        'assessment'
    ).order_by(
        'assessment_id',
        '-submitted_at'
    ).distinct(
        'assessment_id'
    )

    context = {
        'programmes': programmes,
        'latest_attempts': latest_attempts,
    }

    return render(
        request,
        'dashboard.html',
        context
    )




def verify_email(request, token):
    signer = TimestampSigner()

    try:
        user_id = signer.unsign(
            token,
            max_age=60 * 60 * 24
        )

        print("TOKEN VALID!")
        print("USER ID:", user_id)

        user = User.objects.get(pk=user_id)

        profile = user.profile
        profile.email_verified = True
        profile.save()

        profile.refresh_from_db()
        print("EMAIL VERIFIED AFTER SAVING:", profile.email_verified)

        return render(request, 'email_verified.html')

    except SignatureExpired:
        print("ERROR: TOKEN EXPIRED")

    except BadSignature:
        print("ERROR: INVALID TOKEN SIGNATURE")

    except User.DoesNotExist:
        print("ERROR: USER DOES NOT EXIST")

    return render(request, 'email_verification_failed.html')



def send_verification_email(user):
    signer = TimestampSigner()

    token = signer.sign(user.pk)

    verification_url = (
        f"http://127.0.0.1:8000"
        f"{reverse('verify_email', kwargs={'token': token})}"
    )

    print("VERIFICATION URL:", verification_url)

    message = (
        f"Salam {user.first_name},\n\n"
        f"Please click the link below to verify your email:\n\n"
        f"{verification_url}\n\n"
        f"If you did not create this account, ignore this email."
    )

    email = EmailMessage(
        subject='Verify your email address',
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    email.content_subtype = 'plain'
    email.send()


@login_required
def email_verification_sent(request):
    return render(request, 'email_verification_sent.html')

@login_required
def email_verification_required(request):
    return render(request, 'email_verification_required.html')


# ---------------------------------------------------------------
# Learning Levels

def learning_levels(request):
    levels = LearningLevel.objects.filter(is_active=True)

    print("Levels retrieved:", levels.count())
    print("Levels:", list(levels))

    context = {'levels': levels}

    return render(
        request,
        'learning_levels.html',
        context
    )



@login_required
def programme_detail(request, programme_id):
    programme = get_object_or_404(
        Programme,
        id=programme_id,
        is_active=True
    )

    subjects = programme.subjects.filter(
        is_active=True
    ).order_by('sequence')

    context = {
        'programme': programme,
        'subjects': subjects,
    }

    return render(
        request,
        'programme_detail.html',
        context
    )




@login_required
def subject_detail(request, subject_id):
    subject = get_object_or_404(
        Subject,
        id=subject_id,
        is_active=True
    )

    modules = subject.modules.filter(
        is_active=True
    ).order_by('sequence')

    context = {
        'subject': subject,
        'modules': modules,
    }

    return render(
        request,
        'subject_detail.html',
        context
    )



@login_required
def module_detail(request, module_id):
    module = get_object_or_404(
        Module,
        id=module_id,
        is_active=True
    )

    lessons = module.lessons.filter(
        is_active=True
    ).order_by('sequence')

    assessments = module.assessments.filter(
        is_active=True,
        purpose='STANDARD'
    )

    context = {
        'module': module,
        'lessons': lessons,
        'assessments': assessments,
    }

    return render(
        request,
        'module_detail.html',
        context
    )





@login_required
def lesson_detail(request, lesson_id):

    lesson = get_object_or_404(
        Lesson,
        id=lesson_id,
        is_active=True
    )

    # Look for an existing unfinished attempt
    attempt = LessonAttempt.objects.filter(
        user=request.user,
        lesson=lesson,
        status=LessonAttempt.Status.IN_PROGRESS
    ).first()

    # Create a new attempt if none exists
    if attempt is None:

        now = timezone.now()

        attempt = LessonAttempt.objects.create(
            user=request.user,
            lesson=lesson,
            status=LessonAttempt.Status.IN_PROGRESS,
            last_activity_at=now,
            expires_at=now + timedelta(hours=24),
        )


    # Ensure every content block has a state
    # This also fixes older attempts missing block states

    for block in lesson.content_blocks.all():

        LessonAttemptBlockState.objects.get_or_create(
            attempt=attempt,
            content_block=block
        )

        # Retrieve lesson content
        content_blocks = lesson.content_blocks.select_related(
            'question'
        ).prefetch_related(
            'question__answer_options'
        ).order_by('sequence')

        feedback_block_id = None
        is_correct = None
        explanation = None

    if request.method == 'POST':

        block_id = request.POST.get('block_id')
        option_id = request.POST.get('selected_option')

        block = get_object_or_404(
            lesson.content_blocks,
            id=block_id,
            block_type='QUESTION'
        )

        selected_option = get_object_or_404(
            AnswerOption,
            id=option_id,
            question=block.question
        )

        # Find the state for this question block
        block_state = get_object_or_404(
            LessonAttemptBlockState,
            attempt=attempt,
            content_block=block
        )

        # Check the answer
        is_correct = selected_option.is_correct

        # Count previous responses for this block
        response_number = LessonResponse.objects.filter(
            attempt=attempt,
            content_block=block
        ).count() + 1

        # Save the learner's response
        LessonResponse.objects.create(
            attempt=attempt,
            content_block=block,
            question=block.question,
            selected_option=selected_option,
            is_correct=is_correct,
            response_number=response_number,
        )

        # Update the block state
        block_state.last_answer_correct = is_correct

        if is_correct:

            block_state.is_completed = True
            block_state.needs_review = False
            block_state.review_order = None

        else:

            block_state.is_completed = False
            block_state.needs_review = True
            block_state.review_count += 1

            # Place the question at the end of the review queue
            existing_review_orders = (
                attempt.block_states
                .filter(needs_review=True)
                .exclude(content_block=block)
                .values_list('review_order', flat=True)
            )

            highest_order = max(
                [order for order in existing_review_orders if order is not None],
                default=0
            )

            block_state.review_order = highest_order + 1

        block_state.save()

        # Update attempt activity
        attempt.last_activity_at = timezone.now()
        attempt.save(update_fields=['last_activity_at'])

        feedback_block_id = block.id
        explanation = block.question.explanation
        is_correct = selected_option.is_correct


    # Retrieve all block states for this attempt
    block_states = attempt.block_states.select_related(
        'content_block'
    ).order_by(
        'content_block__sequence'
    )

    # Count required blocks
    required_blocks = lesson.content_blocks.filter(
        is_required=True,
        block_type = "QUESTION"
    ).count()

    # Count completed required blocks
    completed_blocks = block_states.filter(
        content_block__is_required=True,
        content_block__block_type='QUESTION',
        is_completed=True
    ).count()

    # Calculate progress
    progress_percentage = (
        (completed_blocks / required_blocks) * 100
        if required_blocks > 0 else 0
    )

    # Retrieve questions waiting for review
    review_blocks = block_states.filter(
        needs_review=True
    ).select_related(
        'content_block',
        'content_block__question'
    ).prefetch_related(
        'content_block__question__answer_options'
    ).order_by(
        'review_order'
    )

    # Check whether all required questions have been attempted
    attempted_blocks = block_states.filter(
        content_block__is_required=True,
        content_block__block_type='QUESTION',
        last_answer_correct__isnull=False
    ).count()

    if attempted_blocks == required_blocks and review_blocks.exists():
        attempt.current_phase = LessonAttempt.Phase.REVIEW
        attempt.save(update_fields=['current_phase'])

    elif attempted_blocks == required_blocks and not review_blocks.exists():
        attempt.status = LessonAttempt.Status.COMPLETED
        attempt.completed_at = timezone.now()
        attempt.save(update_fields=['status', 'completed_at'])   



    context = {
        'lesson': lesson,
        'content_blocks': content_blocks,
        'feedback_block_id': feedback_block_id,
        'is_correct': is_correct,
        'explanation': explanation,
        'attempt': attempt,
        'block_states': block_states,
        'required_blocks': required_blocks,
        'completed_blocks': completed_blocks,
        'progress_percentage': round(progress_percentage),
        'review_blocks': review_blocks,
    }

    return render(
        request,
        'lesson_detail.html',
        context
    )





@login_required
def assessment_detail(request, assessment_id):
    assessment = get_object_or_404(
        Assessment,
        id=assessment_id,
        is_active=True
    )

    assessment_questions = (
        assessment.assessment_questions
        .select_related('question')
        .prefetch_related('question__answer_options')
        .order_by('sequence')
    )

    result = None

    if request.method == 'POST':

        total_points = 0
        earned_points = 0
        question_results = []
        responses_to_save = []

        # Count the total available points
        for assessment_question in assessment_questions:

            question = assessment_question.question
            points = assessment_question.points

            total_points += points

            selected_option_id = request.POST.get(
                f'question_{question.id}'
            )

            selected_option = None

            if selected_option_id:
                selected_option = get_object_or_404(
                    question.answer_options,
                    id=selected_option_id
                )

            is_correct = (
                selected_option is not None
                and selected_option.is_correct
            )

            points_awarded = points if is_correct else 0

            earned_points += points_awarded

            question_results.append({
                'question': question,
                'selected_option': selected_option,
                'is_correct': is_correct,
                'explanation': question.explanation,
            })

            responses_to_save.append({
                'question': question,
                'selected_option': selected_option,
                'is_correct': is_correct,
                'points_awarded': points_awarded,
            })

        percentage = (
            (earned_points / total_points) * 100
            if total_points > 0 else 0
        )

        is_passed = percentage >= assessment.passing_score

        # Save the attempt and its answers together
        with transaction.atomic():

            attempt_number = (
                AssessmentAttempt.objects.filter(
                    user=request.user,
                    assessment=assessment,
                    attempt_type='REGULAR'
                ).count() + 1
            )

            attempt = AssessmentAttempt.objects.create(
                user=request.user,
                assessment=assessment,
                attempt_type='REGULAR',
                attempt_number=attempt_number,
                status='SUBMITTED',
                score=percentage,
                is_passed=is_passed,
                submitted_at=timezone.now(),
            )

            for response in responses_to_save:

                AssessmentResponse.objects.create(
                    attempt=attempt,
                    question=response['question'],
                    selected_option=response['selected_option'],
                    is_correct=response['is_correct'],
                    points_awarded=response['points_awarded'],
                )

        result = {
            'earned_points': earned_points,
            'total_points': total_points,
            'percentage': round(percentage, 2),
            'is_passed': is_passed,
            'question_results': question_results,
        }

    context = {
        'assessment': assessment,
        'assessment_questions': assessment_questions,
        'result': result,
    }

    return render(
        request,
        'assessment_detail.html',
        context
    )




@login_required
def assessment_history(request):

    attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        status='SUBMITTED'
    ).select_related(
        'assessment'
    ).order_by(
        '-submitted_at'
    )

    context = {
        'attempts': attempts,
    }

    return render(
        request,
        'assessment_history.html',
        context
    )