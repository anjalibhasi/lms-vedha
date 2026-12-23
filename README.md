# Vedha LMS — AI-Powered Learning Management System

**Vedha LMS** is a full-stack Learning Management System built with **Python** and **Django**, powered by **Groq AI** to automate course curriculum generation and provide 24/7 AI-assisted student tutoring.

---

## Key Features

### For Educators (Teachers)
* **AI Course Structure Generator:** Automatically generates 6–10 structured, progressive modules with descriptions based on course title, domain, and difficulty level using the Groq API.
* **Course & Content Management:** Create, edit, publish, or delete courses; organize modules; and upload study materials (documents, notes, and media files).
* **Enrollment & Progress Analytics:** Monitor enrolled students, average course progress, and completion rates from the teacher dashboard.

### For Learners (Students)
* **24/7 AI Study Assistant:** Interactive chatbot powered by Groq LLMs to answer technical and academic questions in real time.
* **Structured Enrollment & Learning:** Browse published courses, enroll in active learning paths, access protected course materials, and track module progress.
* **Automated PDF Certificates:** View and download verified course completion certificates generated dynamically using ReportLab.
* **Quizzes & Personalized Learning:** Complete assessments and track personalized learning milestones.

---

## Tech Stack

* **Backend:** Python, Django, Gunicorn
* **AI Integration:** Groq Python SDK (`openai/gpt-oss-120b` & `openai/gpt-oss-20b`)
* **Frontend:** HTML5, CSS3, JavaScript, Django Templates
* **Static File Serving:** WhiteNoise
* **PDF Generation:** ReportLab
* **Database:** SQLite3

---

## Project Structure

```text
lms_project/
├── accounts/               # Student & teacher authentication, profiles, and AI chatbot
├── courses/                # Course CRUD, AI module generation, enrollments, and PDF certificates
├── materials/              # Learning material management
├── quizzes/                # Assessments and quizzes
├── personalized_learning/  # Adaptive learning workflows
├── progress_tracker/       # Student progress tracking
├── templates/              # HTML templates
├── lms_project/            # Project settings, URLs, and WSGI configuration
├── manage.py
└── requirements.txt
```

---

## Local Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/anjalibhasi/lms-vedha.git
   cd lms-vedha
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

5. **Run migrations and start the development server:**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

6. Visit `http://127.0.0.1:8000` in your browser.

---

## Deployment (Render)

This project is ready for deployment on **Render** using **Gunicorn** and **WhiteNoise**:

* **Build Command:**
  ```bash
  pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
  ```
* **Start Command:**
  ```bash
  gunicorn lms_project.wsgi:application
  ```


