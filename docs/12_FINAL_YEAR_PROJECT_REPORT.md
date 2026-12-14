# Final-Year Project Technical Report

**Title**: AI-Powered Digital Scam Prevention and Intelligent Threat Analysis Platform  
**Author / Owner**: Lalith Kumar (`https://github.com/lalithkumar2006`)

---

## Chapter 1: Abstract & Introduction
Digital scams—ranging from credential-harvesting phishing URLs and banking KYC SMS smishing to fraudulent job offers, guaranteed-return crypto schemes, fake e-commerce storefronts, and QR payment traps—pose severe financial and privacy risks. Traditional blocklist-only defenses lag behind zero-hour scam campaigns, while black-box ML detectors fail to explain *why* an artifact is risky. This project delivers **AegisScam AI**, a full-stack cybersecurity platform unifying multi-domain Machine Learning, SHAP/LIME Explainable AI, live Threat Intelligence aggregation, PostgreSQL persistence, and controlled bidirectional Microsoft Excel synchronization.

## Chapter 2: Problem Statement & Objectives
1. Detect and classify digital scams across 8 real-world vectors (URL, SMS, Email, Job Offer, Investment, Phone Number, Online Shopping, QR Code) into `Safe`, `Suspicious`, and `Malicious` with a calibrated `0–100` risk score while never guaranteeing complete safety on clean scans.
2. Explain every ML verdict using SHAP and LIME feature attributions alongside actionable user mitigation advice.
3. Integrate 7 external Threat Intelligence sources with fail-closed availability semantics (`UNAVAILABLE` never treated as `CLEAN`).
4. Maintain an authoritative 17-table PostgreSQL database synchronized bidirectionally with an 11-worksheet cloud Excel workbook via transactional outbox workers and version-checked conflict resolution.

## Chapter 3: System Architecture & Database Design
- See [System Architecture](01_SYSTEM_ARCHITECTURE.md), [Database ER Diagram](02_DATABASE_ER_DIAGRAM.md), and [UML & Flow Diagrams](04_UML_AND_FLOW_DIAGRAMS.md).

## Chapter 4: Machine Learning & Explainable AI Implementation
- See [ML & Explainability Methodology](08_ML_AND_EXPLAINABILITY_METHODOLOGY.md) and [Model Evaluation Report](09_MODEL_EVALUATION_REPORT.md) for measured metrics across Logistic Regression, Random Forest, and XGBoost.

## Chapter 5: Bidirectional Excel Synchronization Architecture
- See [Excel Synchronization Guide](07_EXCEL_SYNCHRONIZATION_GUIDE.md).

## Chapter 6: Testing, Security & Deployment
- See [Security & Access Control](10_SECURITY_AND_COMPLIANCE.md), [Testing Report](13_TESTING_REPORT.md), and [Installation & Deployment Guide](06_INSTALLATION_AND_DEPLOYMENT_GUIDE.md).

## Chapter 7: Conclusion & Future Scope
AegisScam AI demonstrates how explainable machine learning, multi-feed threat intelligence, strict RBAC, and resilient PostgreSQL-to-Excel synchronization can be unified into a practical, deployable anti-scam defense platform. Future extensions include transformer-based multilingual SMS/voice analysis, browser extension real-time link protection, and automated STIX/TAXII threat-feed exchange.
