# Talib Application

## Overview

The Talib is an interactive educational web application designed to help learners study Islamic subjects through a structured, engaging and accessible online learning experience.

Inspired by language-learning platforms such as Duolingo, the application organises Islamic studies into programmes, subjects, modules and individual lessons. Learners can work through educational content, complete assessments, track their progress and unlock further learning opportunities as they develop their knowledge.

The platform also supports learners with different levels of prior knowledge. During registration, learners select their starting level. Beginners can begin with the introductory programme, while learners with previous knowledge can complete a placement assessment to determine whether they qualify to enter an intermediate programme.

The main objective is to make Islamic learning more accessible through a structured progression system, interactive assessments and a clear view of individual learning achievements.

## Screenshots

Screenshots of the application will be added here.

![Application homepage](Screenshots/homepage.png)

![Registration page](Screenshots/registration.png)

![Login page](Screenshots/login.png)

![Complete profile page](Screenshots/complete-profile.png)

![Learner dashboard](Screenshots/dashboard.png)

![Programme page](Screenshots/programme.png)

![Subject page](Screenshots/subject.png)

![Module page](Screenshots/module.png)

![Lesson page](Screenshots/lesson.png)

![Assessment page](Screenshots/assessment.png)

![Assessment results](Screenshots/assessment-results.png)

*Replace the example image paths with the actual screenshot filenames in your project.*

## Technologies Used

1. **Python** – Main programming language.
2. **Django** – Python web framework used to develop the application.
3. **Django ORM** – Used to interact with the database and manage application models.
4. **PostgreSQL** – Relational database used to store user accounts, learning content, assessments and progress records.
5. **Django Templates** – Used to render dynamic HTML pages.
6. **HTML** – Application page structure.
7. **CSS** – Styling and responsive layouts.
8. **JavaScript** – Client-side interactions and interface enhancements.

## Getting Started

### Prerequisites

Before running the application locally, make sure you have installed:

- Python 3
- PostgreSQL
- pip
- Git

### Installation

1. Clone the repository:

   ```bash
   git clone [YOUR_REPOSITORY_URL]
   ```

2. Navigate into the project directory:

   ```bash
   cd [PROJECT_DIRECTORY]
   ```

3. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

4. Activate the virtual environment.

   **Windows:**

   ```bash
   venv\Scripts\activate
   ```

   **macOS/Linux:**

   ```bash
   source venv/bin/activate
   ```

5. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Configure your environment variables and PostgreSQL database connection.

   Make sure your Django settings contain the correct database credentials. Keep passwords and secret keys out of the repository.

7. Run database migrations:

   ```bash
   python manage.py migrate
   ```

8. Create a Django administrator account (optional):

   ```bash
   python manage.py createsuperuser
   ```

9. Start the development server:

   ```bash
   python manage.py runserver
   ```

10. Open the application in your browser:

    ```text
    http://127.0.0.1:8000/
    ```

### Deployed Application

**Live application:** [Add deployment URL]

**GitHub repository:** https://github.com/WaleedHaji/Project-Unit-4-Talib

## User Stories

1. As a new user, I want to register an account so that I can access the learning platform.

2. As a user, I want to verify my email address so that my account can be activated securely.

3. As a learner, I want to complete my profile and select my starting level so that the application can direct me to an appropriate learning programme.

4. As a beginner, I want to start with introductory Islamic studies so that I can develop my knowledge from the foundations.

5. As an intermediate learner, I want to complete a placement assessment so that I can demonstrate my existing knowledge and potentially access a more advanced programme.

6. As a learner, I want to view available programmes and subjects so that I can understand the structure of my learning journey.

7. As a learner, I want to complete lessons in sequence so that I develop my knowledge progressively.

8. As a learner, I want to complete module and subject assessments so that I can evaluate my understanding of the content.

9. As a learner, I want to pass assessments to unlock further learning content and programmes.

10. As a learner, I want to view my assessment history and results so that I can monitor my performance.

11. As a learner, I want to complete a programme promotion assessment so that I can demonstrate my understanding before progressing to the next programme.

12. As a learner, I want to access my dashboard so that I can see my available programmes and learning progress.

## Database Design

The application uses PostgreSQL as its relational database, with Django models defining the relationships between users, learning content and assessment records.

The main database entities include:

| Model | Purpose |
|---|---|
| User | Stores user authentication and account information. |
| Profile | Stores additional learner information, including starting level and email verification status. |
| LearningLevel | Defines the different learning levels available on the platform. |
| Programme | Groups learning content into structured programmes. |
| ProgrammePrerequisite | Defines the requirements that must be met before a programme can be unlocked. |
| Subject | Organises programme content into subjects. |
| Module | Divides subjects into smaller learning sections. |
| Lesson | Stores individual learning lessons. |
| LessonAttempt | Records learner lesson completion and activity. |
| Assessment | Stores module, subject, placement and promotion assessments. |
| Question | Stores assessment questions. |
| AnswerOption | Stores the possible answers for each question. |
| AssessmentQuestion | Connects questions to assessments and defines their sequence and points. |
| AssessmentAttempt | Records learner assessment submissions, scores and pass/fail results. |
| AssessmentResponse | Stores the learner's selected answers and whether they were correct. |

### Main Database Relationships

The general learning structure follows this hierarchy:

```text
LearningLevel
    |
    └── Programme
          |
          ├── ProgrammePrerequisite
          |
          └── Subject
                |
                └── Module
                      |
                      ├── Lesson
                      |
                      └── Assessment

Assessment
    |
    └── AssessmentQuestion
          |
          └── Question
                |
                └── AnswerOption

User
    |
    └── Profile
    |
    ├── LessonAttempt
    |
    └── AssessmentAttempt
          |
          └── AssessmentResponse
```

The relationships above provide a structured way to manage educational content and track learner activity.

## Routes

The following are the main application route groups. The exact URL patterns should be checked against the project's `urls.py` files before publishing this section.

### Authentication and Profile Routes

| Method | Route | Description |
|---|---|---|
| GET/POST | `/register/` | Displays the registration form and creates a user account. |
| GET/POST | `/login/` | Allows users to sign in. |
| GET | `/logout/` | Signs the current user out. |
| GET | `/complete-profile/` | Displays the learner profile completion form. |
| POST | `/complete-profile/` | Saves the learner's profile and starting level. |
| GET | `/verify-email/<token>/` | Verifies the user's email address using a verification token. |

### Learning Routes

| Method | Route | Description |
|---|---|---|
| GET | `/dashboard/` | Displays the learner dashboard and unlocked programmes. |
| GET | `/programmes/<id>/` | Displays a programme and its learning content. |
| GET | `/subjects/<id>/` | Displays the subjects and associated learning content. |
| GET | `/modules/<id>/` | Displays the lessons within a module. |
| GET | `/lessons/<id>/` | Displays an individual lesson. |
| POST | `/lessons/<id>/` | Records lesson completion or learner activity. |

*The paths above are illustrative. Replace them with the actual URL patterns if they differ.*

### Assessment Routes

| Method | Route | Description |
|---|---|---|
| GET | `/assessments/<id>/` | Displays an assessment and its questions. |
| POST | `/assessments/<id>/` | Submits answers, calculates the score and records the attempt. |

Assessment purposes include:

- **Standard assessments:** Used to evaluate understanding of module and subject content.
- **Placement assessments:** Used to assess the existing knowledge of learners selecting an intermediate starting level.
- **Promotion assessments:** Used to determine whether learners qualify to progress to another programme.

## Features

### User Accounts and Profiles

- User registration and authentication.
- Email verification.
- Learner profile completion.
- Starting-level selection during onboarding.

### Structured Learning Programmes

- Learning levels and programmes.
- Subjects organised within programmes.
- Modules organised within subjects.
- Lessons organised within modules.
- Sequential lesson and content unlocking.

### Placement and Progression

- Placement assessments for intermediate learners.
- Programme prerequisites.
- Programme unlocking based on successful assessment results.
- Direct URL access restrictions to prevent learners from bypassing progression requirements.

### Assessments and Results

- Module and subject assessments.
- Programme promotion assessments.
- Automatic answer checking and score calculation.
- Configurable assessment passing scores.
- Assessment attempt history.
- Placement assessment restricted to one attempt per learner and assessment.
- Multiple attempts for promotion assessments.

### Learner Dashboard

- Displays available programmes.
- Shows locked and unlocked programmes.
- Displays assessment attempt history.
- Shows successful assessment results.

## Future Enhancements

There are several features I would like to introduce to improve the learning experience:

1. **Placement assessment results page** – Display scores, feedback, correct answers and explanations immediately after completing a placement assessment.
2. **Improved learner dashboard** – Introduce visual progress indicators, completion percentages and learning statistics.
3. **Achievement and badge system** – Reward learners for completing lessons, passing assessments and reaching milestones.
4. **Certificates of completion** – Generate certificates when learners successfully complete programmes.
5. **Daily learning goals** – Encourage consistent learning through daily targets and streaks.
6. **Learning reminders** – Send notifications to encourage learners to continue their studies.
7. **Improved assessment experience** – Introduce more interactive question types and detailed explanations.
8. **Responsive interface improvements** – Further optimise the application for mobile and tablet devices.
9. **Admin content management improvements** – Make it easier to create and manage programmes, subjects, modules, lessons and assessments.
10. **Learning analytics** – Provide more detailed insights into learner performance and areas that may require improvement.

## Credits

Omar Kamal
Jameela Asad
Sayed Hamed Mohammed
W3school