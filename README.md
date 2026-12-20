# 🏠 Sahulat AI — Multi-Agent Service Concierge

### Your Everyday AI-Powered Service Assistant

Sahulat AI is an intelligent multi-agent service concierge designed to simplify everyday service bookings and customer support. It uses Agentic AI to coordinate specialized agents that help users discover home service providers, arrange healthcare appointments, retrieve service policies, and manage bookings through a single conversational interface.

The system uses **LangGraph** for multi-agent orchestration, **Google Gemini** for natural language understanding, **Streamlit** for the interactive dashboard, and **SQLite** for persistent data storage.

---

## 🎯 Project Overview

Customers often need to use different platforms to find home service providers, arrange healthcare appointments, and resolve payment or booking-related questions.

Sahulat AI addresses this problem by bringing these services together in one intelligent application.

Instead of functioning as a basic chatbot, Sahulat AI uses multiple specialized AI agents that collaborate through an orchestrator. Each agent is responsible for a particular task and can access relevant tools and datasets to provide accurate responses and perform controlled actions.

### Key Objectives

- Simplify access to everyday services.
- Automate provider discovery and appointment booking.
- Provide accurate policy and customer support information.
- Coordinate multiple specialized AI agents.
- Maintain booking history and customer preferences.
- Ensure safe execution of booking and payment-related actions.

---

## ✨ Key Features

- **Multi-Agent Architecture:** Specialized agents coordinated through a central orchestrator.
- **Intelligent Service Discovery:** Search for home service providers using service categories and locations.
- **Healthcare Appointments:** Find healthcare providers and appointment availability.
- **Smart Booking Management:** Retrieve available slots and create bookings after explicit user confirmation.
- **Policy Assistant:** Retrieve information about refunds, cancellations, payments, and service policies.
- **Persistent Storage:** Store bookings and agent events using SQLite.
- **Agent Monitoring:** Track agent handoffs, tool executions, and application events.
- **Bilingual Interaction:** Designed to support English and Roman Urdu.
- **Simulated Wallet:** Demonstrate controlled payment workflows without processing real financial transactions.
- **Evaluation Framework:** Test the system using predefined scenarios and expected outcomes.

---

## 🧠 Multi-Agent Architecture

Sahulat AI follows a multi-agent architecture in which a central orchestrator identifies user intent and delegates tasks to specialized agents.

### 1. Orchestrator Agent

The orchestrator acts as the central coordinator.

Responsibilities:
- Understand user requests.
- Identify user intent.
- Route requests to the appropriate specialist agent.
- Maintain shared conversation state.
- Coordinate agent handoffs.
- Collect and return final responses.

### 2. Home Services Agent

Handles requests related to household services.

Responsibilities:
- Search for electricians, plumbers, AC technicians, cleaners, and other service providers.
- Filter providers according to location and service category.
- Check provider availability.
- Present suitable service options.
- Manage booking requests after user confirmation.

### 3. Health Appointment Agent

Handles healthcare-related appointment requests.

Responsibilities:
- Understand healthcare service requirements.
- Search for relevant healthcare providers.
- Check available appointment slots.
- Present suitable appointment options.
- Process confirmed appointment requests.

### 4. Policy & Support Agent

Handles customer support and policy-related requests.

Responsibilities:
- Retrieve cancellation policies.
- Explain refund conditions.
- Answer payment-related questions.
- Provide service policy information.
- Escalate appropriate requests to human support.

---

## 🔄 Agent Workflow

The application follows this general workflow:

1. User submits a request through the Streamlit interface.
2. The Orchestrator Agent identifies the request intent.
3. The request is routed to the appropriate specialist agent.
4. The specialist agent selects and executes relevant tools.
5. The system retrieves information from datasets or policy documents.
6. If an action is required, the system requests explicit user confirmation.
7. The confirmed action is executed and stored in SQLite.
8. The result is returned to the user.

### Architecture Diagram

```mermaid
flowchart TD
    A[User Interface - Streamlit] --> B[Orchestrator Agent]

    B --> C{Intent Detection}

    C -->|Home Services| D[Home Services Agent]
    C -->|Healthcare| E[Health Agent]
    C -->|Policies and Support| F[Policy Agent]

    D --> G[Provider Search]
    D --> H[Availability Search]

    E --> I[Healthcare Provider Search]

    F --> J[Policy Retrieval]

    G --> K[Confirmation Workflow]
    H --> K
    I --> K

    K --> L{User Confirmation}

    L -->|Confirmed| M[Execute Booking]
    L -->|Declined| N[Cancel Pending Action]

    M --> O[SQLite Database]
    J --> P[Final Response]
    N --> P
    O --> P
    P --> Q[User]
```

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core programming language |
| LangGraph | Multi-agent orchestration |
| Google Gemini | Natural language understanding and AI responses |
| Streamlit | Interactive frontend |
| Pandas | Dataset loading and processing |
| SQLite | Persistent database |
| Python-dotenv | Environment variable management |
| Pytest | Automated testing |
| Docker | Application containerization (planned extension) |

---

## 📂 Project Structure

```text
Sahulat_AI/
│
├── app.py
├── database.py
├── data_loader.py
├── logger_config.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
├── README.md
│
├── agents/
│   ├── __init__.py
│   ├── orchestrator.py
│   ├── home_agent.py
│   ├── health_agent.py
│   └── policy_agent.py
│
├── tools/
│   ├── __init__.py
│   ├── provider_search.py
│   ├── availability.py
│   ├── booking.py
│   ├── policy_retrieval.py
│   └── wallet.py
│
├── data/
│   ├── customers.csv
│   ├── providers.csv
│   ├── services.csv
│   ├── provider_availability.csv
│   ├── bookings.csv
│   └── sahulat_policies_faq.md
│
├── database/
│   └── sahulat.db
│
├── logs/
│   └── app.log
│
└── tests/
    ├── __init__.py
    └── test_data.py
```

---

## 📊 Dataset Information

The project uses the synthetic Sahulat Data Pack provided for the hackathon.

The dataset contains information about customers, service providers, available services, bookings, payments, reviews, and provider availability.

### Main Dataset Files

| Dataset | Description |
|---|---|
| `customers.csv` | Customer information and preferences |
| `providers.csv` | Service provider profiles |
| `services.csv` | Available service categories |
| `provider_availability.csv` | Provider appointment slots |
| `bookings.csv` | Historical booking records |
| `sahulat_policies_faq.md` | Service policies and frequently asked questions |

### Dataset Usage

- Provider information is used for service discovery.
- Availability records are used to retrieve appointment slots.
- Historical bookings provide reference data.
- Policy documents provide grounded customer support responses.
- Customer information can support personalized interactions.

Only the supplied synthetic dataset is intended for this hackathon implementation.

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure you have installed:

- Python 3.12
- Visual Studio Code
- Git
- Google Gemini API key

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate into the project folder:

```bash
cd Sahulat_AI
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Obtain your API key from:

https://aistudio.google.com/apikey

Never upload your actual API key to GitHub.

### Step 5: Run the Application

```bash
python -m streamlit run app.py
```

Open the application in your browser:

```text
http://localhost:8501
```

---

## 🗄️ Database Design

Sahulat AI uses SQLite for persistent data storage.

The database includes the following tables:

### Bookings
Stores confirmed service and appointment bookings.

### Agent Events
Stores agent execution events, tool calls, and workflow status.

### Session Memory
Stores relevant customer preferences and session information.

### Wallet Transactions
Stores simulated wallet transaction records.

The database allows booking information and application activity to persist beyond individual application sessions.

---

## 🛡️ Safety and Guardrails

Sahulat AI incorporates safety controls to prevent unauthorized or incorrect actions.

- Explicit user confirmation before booking creation.
- Confirmation before simulated wallet transactions.
- Spending limit validation.
- Provider and appointment availability verification.
- Missing-information handling.
- Safe cancellation handling.
- Policy-grounded responses.
- Human support escalation for appropriate requests.
- Protection of API keys and sensitive credentials.
- Avoidance of unnecessary personal information in application logs.

The wallet is simulated and does not process real financial transactions.

---

## 🧪 Evaluation and Testing

The application is designed to be evaluated using ten predefined scenarios.

| Test | Expected Behavior |
|---|---|
| Electrician booking | Retrieve matching providers |
| AC technician request | Route to Home Services Agent |
| GP appointment | Route to Health Agent |
| Refund question | Retrieve refund policy |
| Cancellation question | Retrieve cancellation policy |
| Missing location | Ask user for location |
| Unavailable slot | Suggest alternatives |
| Declined booking | Do not create booking |
| Excessive payment | Reject transaction |
| Unsafe request | Refuse or escalate appropriately |

### Evaluation Metric

```text
Pass Rate = (Passed Scenarios / Total Scenarios) × 100
```

Actual test results should be recorded after running the evaluation suite.

To execute automated tests:

```bash
python -m pytest tests/ -v
```

---

## 🚀 Future Improvements

Potential future enhancements include:

- Advanced conversational memory.
- Voice-based service requests.
- More robust English and Roman Urdu understanding.
- LangSmith integration for advanced agent tracing.
- Docker-based deployment.
- Automated CI/CD workflows.
- Advanced provider recommendation algorithms.
- Real-time notifications.
- Advanced analytics and performance monitoring.
- Integration with secure external payment services.

---
## 📸 Application Screenshots

### Dashboard
![Sahulat AI Dashboard](screenshots/sahulat_pic1.png)

### Providers & Bookings
![Sahulat AI Bookings](screenshots/sahulat_pic2.png)

![Sahulat AI Agent Monitoring](screenshots/sahulat_pic3.png)

## 🎯 Project Goals

The main goal of Sahulat AI is to demonstrate how multi-agent systems can solve practical service coordination problems.

By combining specialized AI agents, real dataset retrieval, controlled tool execution, persistent storage, and an interactive dashboard, the project demonstrates an applied use of Agentic AI in an everyday service environment.

---

## 👩‍💻 Developer

**Asma Hassan**

Artificial Intelligence & Data Science

FemHack 2026 — Final Hackathon

---

## 📜 Disclaimer

Sahulat AI is an educational hackathon prototype developed using synthetic data. It is not a production-ready healthcare, financial, or service-booking platform. All payment operations are simulated, and healthcare functionality is limited to appointment coordination rather than medical diagnosis or treatment advice.

---
*Deployed live on Streamlit Community Cloud.*

# Sahulat AI — Your Everyday Service Concierge

**Live Demo:** [Open Sahulat AI Application](https://sahulat-ai-appuct-omeaujysmdeaaanxb8dkjq.streamlit.app/)

Sahulat AI is an AI-powered multi-agent service concierge designed to help users discover services, find providers, check availability, and manage bookings through an intelligent conversational interface.

**Built with Python, LangGraph, Gemini AI, Streamlit and SQLite.**

🏠 *Sahulat AI — Making Everyday Services Smarter.*
