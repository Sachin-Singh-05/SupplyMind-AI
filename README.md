# 🚀 SupplyMind AI

### Autonomous Supply Chain Intelligence & Risk Management System

\<p align="center">
&#x20; \<b>From Supply Chain Intelligence to Autonomous Procurement Decisions.\</b>
\</p>

\<p align="center">
&#x20; An AI-powered multi-agent platform that transforms traditional supply chain operations into intelligent, automated, and human-supervised decision-making workflows.
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.12+-blue?logo=python\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/Agentic%20AI-Multi--Agent-purple](https://img.shields.io/badge/Agentic%20AI-Multi--Agent-purple)" />
&#x20; \<img src="[https://img.shields.io/badge/Framework-LangGraph-green](https://img.shields.io/badge/Framework-LangGraph-green)" />
&#x20; \<img src="[https://img.shields.io/badge/LLM-Groq-orange](https://img.shields.io/badge/LLM-Groq-orange)" />
&#x20; \<img src="[https://img.shields.io/badge/Database-PostgreSQL-blue?logo=postgresql](https://img.shields.io/badge/Database-PostgreSQL-blue?logo=postgresql)" />
&#x20; \<img src="[https://img.shields.io/badge/Status-Active-success](https://img.shields.io/badge/Status-Active-success)" />
\</p>

---

## 📌 Overview

SupplyMind AI is an autonomous supply chain intelligence platform built using **Python, LangGraph, and Large Language Models (LLMs)**.

The system uses a specialized multi-agent architecture to analyze different aspects of supply chain operations, including:

- Demand analysis and forecasting.
- Inventory monitoring and shortage detection.
- Supplier reliability and quality evaluation.
- Supply chain risk identification.
- Procurement planning and optimization.

Instead of relying on a single AI model, SupplyMind AI coordinates multiple specialized agents through a centralized Supervisor Agent.

The platform also incorporates **Human-in-the-Loop (HITL)** mechanisms to ensure that important procurement decisions are reviewed and authorized before execution.

### 🎯 Project Objectives

- Automate repetitive supply chain analysis.
- Improve inventory and procurement decision-making.
- Identify potential supplier and operational risks.
- Optimize procurement decisions using mathematical optimization.
- Introduce controlled AI-driven workflows with human supervision.

---

## ✨ Key Features

| Feature                     | Description                                            |
| --------------------------- | ------------------------------------------------------ |
| 🤖 Multi-Agent Architecture | Specialized agents coordinated using LangGraph.        |
| 🧠 LLM-Powered Intelligence | Context-aware reasoning and tool calling.              |
| 📈 Demand Intelligence      | Analyze historical sales and demand trends.            |
| 📦 Inventory Intelligence   | Detect critical stock levels and reorder requirements. |
| 🏭 Supplier Evaluation      | Analyze supplier reliability and quality.              |
| ⚠️ Risk Intelligence        | Identify supply chain risks and operational issues.    |
| 💰 Procurement Optimization | Optimize procurement decisions using OR-Tools.         |
| 🧑‍💻 Human-in-the-Loop     | Human approval before sensitive procurement actions.   |
| 🔄 Workflow Revalidation    | Modify and revalidate procurement decisions.           |
| 📋 Audit Trail              | Maintain procurement approval history.                 |
| 💾 Persistent State         | Support workflow checkpointing and recovery.           |

---

## 🏗️ System Architecture

SupplyMind AI follows a **Supervisor-based Multi-Agent Architecture**.

The Supervisor Agent understands incoming requests, coordinates specialized agents, and consolidates their findings into a unified supply chain intelligence workflow.

### High-Level Architecture

```mermaid
flowchart TB

    USER(["👤 User Request"])

    SUP["🧠 Supervisor Agent"]

    subgraph INTELLIGENCE["Multi-Agent Intelligence Layer"]
        D["📈 Demand Agent"]
        I["📦 Inventory Agent"]
        S["🏭 Supplier Agent"]
        R["⚠️ Risk Agent"]
        P["💰 Procurement Agent"]
    end

    TOOLS["🔧 Tool Calling & Data Processing"]

    OPT["📊 Procurement Optimizer"]

    VAL["🛡️ Policy Validation"]

    HITL{"🧑‍💻 Human Approval"}

    EXEC["✅ Purchase Order Execution"]

    REJECT["❌ Rejected / Blocked"]

    MODIFY["✏️ Modification & Revalidation"]

    AUDIT["📋 Procurement Audit Trail"]

    USER --> SUP

    SUP --> D
    SUP --> I
    SUP --> S

    D --> TOOLS
    I --> TOOLS
    S --> TOOLS

    TOOLS --> R
    R --> P

    P --> OPT
    OPT --> VAL
    VAL --> HITL

    HITL -->|Approve| EXEC
    HITL -->|Reject| REJECT
    HITL -->|Modify| MODIFY

    MODIFY --> VAL

    EXEC --> AUDIT
    REJECT --> AUDIT

    style SUP fill:#2563eb,color:#fff,stroke:#1d4ed8
    style HITL fill:#f59e0b,color:#111,stroke:#d97706
    style EXEC fill:#16a34a,color:#fff,stroke:#15803d
    style REJECT fill:#dc2626,color:#fff,stroke:#b91c1c
```

---

## 🤖 Multi-Agent Architecture

SupplyMind AI uses specialized agents, each responsible for a particular supply chain function.

### 1. Supervisor Agent

- Understands incoming user requests.
- Coordinates specialized agents.
- Determines the required analysis workflow.
- Aggregates agent outputs into a unified response.

### 2. Demand Agent

- Analyzes historical sales records.
- Identifies demand trends.
- Compares recent and previous demand periods.
- Provides demand intelligence for procurement planning.

### 3. Inventory Agent

- Monitors product inventory levels.
- Identifies critical stock shortages.
- Detects products requiring replenishment.
- Provides inventory insights for procurement decisions.

### 4. Supplier Agent

- Evaluates supplier reliability.
- Analyzes supplier performance and quality.
- Identifies potential supplier-related issues.
- Provides supplier intelligence for risk assessment.

### 5. Risk Agent

- Evaluates supply chain risks.
- Consolidates demand, inventory, and supplier intelligence.
- Identifies potential operational vulnerabilities.
- Provides risk insights for decision-making.

### 6. Procurement Agent

- Analyzes procurement requirements.
- Coordinates procurement planning.
- Uses optimization mechanisms to support purchasing decisions.
- Generates procurement recommendations and purchase order drafts.

---

## 🛠️ Technology Stack

| Category              | Technologies       |
| --------------------- | ------------------ |
| Programming Language  | Python             |
| Agent Orchestration   | LangGraph          |
| LLM Framework         | LangChain          |
| LLM Provider          | Groq               |
| Backend Framework     | FastAPI            |
| Frontend              | Streamlit          |
| Database              | PostgreSQL, SQLite |
| ORM                   | SQLAlchemy         |
| Optimization          | Google OR-Tools    |
| Data Processing       | Pandas, NumPy      |
| Data Visualization    | Plotly, Matplotlib |
| Validation            | Pydantic           |
| ASGI Server           | Uvicorn            |
| Dependency Management | uv                 |
| Testing               | Pytest             |

---

## 🔄 Workflow Execution

The platform follows a structured workflow:

1. **Request Understanding:** The Supervisor Agent interprets the user's supply chain request.
2. **Task Coordination:** Relevant specialized agents are invoked.
3. **Data Analysis:** Agents process available supply chain data using their tools.
4. **Risk Intelligence:** Findings are consolidated to identify operational risks.
5. **Procurement Planning:** Procurement requirements are evaluated.
6. **Optimization:** The procurement optimizer generates an optimized purchasing plan.
7. **Policy Validation:** Procurement decisions are checked against defined policies.
8. **Human Approval:** The proposed purchase order is presented for human review.
9. **Execution:** Approved decisions proceed through the execution workflow.
10. **Audit Logging:** Approval decisions and workflow events are recorded.

---

## 🧑‍💻 Human-in-the-Loop Procurement

One of the major features of SupplyMind AI is its human-supervised procurement workflow.

Rather than allowing an AI agent to independently execute every procurement decision, the system introduces an approval mechanism using LangGraph.

### Approval Workflow

```mermaid
flowchart TD

    A["📄 Purchase Order Draft"]
    B["🛡️ Policy Validation"]
    C{"Human Decision"}

    D["✅ APPROVE"]
    E["❌ REJECT"]
    F["✏️ MODIFY"]

    G["🚀 Execute Purchase Order"]
    H["🚫 Rejected Purchase Order"]
    I["🔄 Apply Modifications"]
    J["🔍 Revalidate Purchase Order"]

    K["📋 Audit Trail"]

    A --> B
    B --> C

    C -->|Approve| D
    C -->|Reject| E
    C -->|Modify| F

    D --> G
    E --> H
    F --> I

    I --> J
    J --> B

    G --> K
    H --> K

    style C fill:#f59e0b,color:#111
    style G fill:#16a34a,color:#fff
    style H fill:#dc2626,color:#fff
```

### Supported Approval Decisions

| Decision   | Action                                       |
| ---------- | -------------------------------------------- |
| APPROVE    | Authorize the proposed procurement workflow. |
| REJECT     | Reject the proposed purchase order.          |
| MODIFY     | Request changes to procurement details.      |
| REVALIDATE | Validate the modified purchase order again.  |

### Key Engineering Concepts

- LangGraph state management.
- Human-in-the-loop interrupts.
- Conditional workflow routing.
- Procurement policy validation.
- Modification and revalidation.
- Persistent workflow checkpointing.
- Approval history and audit trails.

---

## 💰 Procurement Optimization

SupplyMind AI incorporates mathematical optimization to support procurement planning.

The procurement optimizer uses Google OR-Tools to evaluate procurement decisions under defined constraints.

The objective is to identify suitable procurement selections while considering factors such as:

- Procurement cost.
- Product requirements.
- Inventory shortages.
- Replenishment needs.
- Defined purchasing constraints.

The optimizer produces a procurement solution that can be passed through the policy validation and human approval workflow.

---

## 📁 Project Structure

The repository follows a modular Python project structure.

```text
SupplyMind-AI/
│
├── data/
│   └── Sample supply chain datasets
│
├── frontend/
│   └── Streamlit application
│
├── src/
│   └── supplymind/
│       ├── agents/
│       ├── tools/
│       ├── models/
│       ├── graph/
│       ├── approval/
│       ├── database/
│       └── schemas/
│
├── tests/
│   └── Automated tests
│
├── .gitignore
├── .python-version
├── pyproject.toml
├── requirements-full.txt
├── uv.lock
└── README.md
```

*Note: The structure above describes the major architectural modules. Refer to the repository for the actual implementation and available files.*

---

## ⚙️ Installation

### Prerequisites

Make sure you have:

- Python 3.12 or higher.
- Git.
- uv package manager.
- Groq API key.

### 1. Clone the Repository

```bash
git clone https://github.com/Sachin-Singh-05/SupplyMind-AI.git

cd SupplyMind-AI
```

### 2. Install uv

```bash
pip install uv
```

### 3. Install Project Dependencies

```bash
uv sync
```

This installs dependencies declared in `pyproject.toml` and uses the project's lockfile.

---

## 🔐 Environment Configuration

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_groq_api_key

DATABASE_URL=your_database_connection_string
```

Replace the placeholders with your actual configuration.

**Important:** Never commit your `.env` file or expose API keys and database credentials publicly.

---

## ▶️ Running the Application

The project includes a Python application, a Streamlit frontend, and a LangGraph-based workflow.

Install dependencies first:

```bash
uv sync
```

Run the application using the entry point configured in the project:

```bash
uv run supplymind-ai
```

If you use a different workflow entry point in your local implementation, refer to its corresponding module and execution instructions.

For the Streamlit interface, use the actual frontend script present in the `frontend/` directory:

```bash
uv run streamlit run frontend/<your_frontend_script>.py
```

---

## 💬 Example Queries

Try these example supply chain requests:

**1. Complete Supply Chain Analysis**

```text
Perform a complete supply chain analysis.
Analyze demand trends, identify products with critical inventory
shortages, evaluate supplier reliability and quality,
and summarize the findings.
```

**2. Inventory Intelligence**

```text
Analyze current inventory levels and identify products
requiring immediate replenishment.
```

**3. Supplier Risk Analysis**

```text
Evaluate supplier reliability and identify potential
supply chain risks.
```

**4. Procurement Planning**

```text
Analyze critical inventory shortages and generate
an optimized procurement plan.
```

**5. Human Approval Workflow**

```text
Generate a procurement purchase order and initiate
the human approval workflow.
```

---

## 🖥️ Screenshots

Screenshots of the application, agent execution, and procurement approval workflow will be added here.

Suggested screenshots:

| Screenshot               | Description                           |
| ------------------------ | ------------------------------------- |
| Application Dashboard    | Main SupplyMind AI interface          |
| Agent Execution          | Multi-agent workflow execution        |
| Demand Analysis          | Demand intelligence output            |
| Inventory Analysis       | Inventory shortage identification     |
| Procurement Optimization | Optimized procurement results         |
| Human Approval           | Approve, Reject, and Modify interface |

---

## 🚀 Future Enhancements

- [ ] Complete FastAPI backend integration.
- [ ] Docker-based containerized deployment.
- [ ] AWS cloud deployment.
- [ ] Advanced supplier risk prediction.
- [ ] Real-time inventory monitoring.
- [ ] Enhanced procurement analytics dashboard.
- [ ] Advanced agent observability and tracing.
- [ ] Role-based access control.
- [ ] Production-grade authentication and authorization.
- [ ] Advanced workflow monitoring and notifications.

---

## 👨‍💻 Author

**Sachin Singh**

B.E. – Artificial Intelligence and Data Science
M.B.M. University, Jodhpur

\<p>   \<a href="[https://github.com/Sachin-Singh-05](https://github.com/Sachin-Singh-05)">     \<img src="[https://img.shields.io/badge/GitHub-Sachin--Singh--05-black?logo=github](https://img.shields.io/badge/GitHub-Sachin--Singh--05-black?logo=github)" />   \</a> \</p>

---

\<p align="center">
&#x20; \<b>Built with Python, LangGraph, and Agentic AI.\</b>
&#x20; \<br>
&#x20; Turning Supply Chain Complexity into Intelligent Decisions. 🚀
\</p>
