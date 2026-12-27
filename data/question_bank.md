# Annex Question Bank

## Conventions
- Question types: `Y/N` yes or no, `S` single choice, `M` multiple choice, `T` free text, `N` number, `L` maturity scale 0 to 4 (none, ad hoc, defined, implemented, measured). Every question also allows Not sure, Not applicable, a note and an evidence reference.
- Maps to lists the controls an answer informs. Plain numbers such as `5.15` are ISO/IEC 27001:2022 Annex A controls (`A.5.15`). IDs that start with `A.`, such as `A.5.4`, are ISO/IEC 42001:2023 Annex A controls. `Clause` means a management-system clause.
- Module rules: Core is always asked. The AI module is asked when `AI01` is anything other than none, or when the profile says AI is used. The Privacy module is always asked. Each Sector module is asked when that sector is selected in the profile (several may be selected).

## Module C: Core (all organizations)

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| C01 | Legal name, registered address, and every country where you have offices, plants, data centres or staff? | T | 5.31 |
| C02 | Describe the scope: business units, locations, systems, products and services in scope, and anything deliberately excluded. | T | Clause 4.3 |
| C03 | How many people work in the organization, including contractors? (1-10, 11-50, 51-250, 251-1000, over 1000) | S | 5.2, 6.3 |
| C04 | Is there an information security policy approved by top management and communicated to staff? | Y/N | 5.1, 5.4, 5.37 |
| C05 | Who is responsible for information security? (dedicated CISO or security manager, part-time role, outsourced, nobody) | S | 5.2, 5.3 |
| C06 | Do you run a documented risk assessment? State the method, how often, and who approves risk treatment. | T | Clause 6.1.2, 5.36 |
| C07 | Do you keep an inventory of information assets, systems and applications, each with a named owner? | Y/N | 5.9, 5.10, 5.11 |
| C08 | Is information classified and labelled by sensitivity, with handling rules for each class? | Y/N | 5.12, 5.13, 5.14 |
| C09 | How are accounts created, reviewed and removed? (automated through an identity provider, manual process, ad hoc) | S | 5.15, 5.16, 5.18 |
| C10 | Is multi-factor authentication enforced for remote access, administrators, email and cloud services? (all, some, none) | S | 5.17, 8.5 |
| C11 | Is privileged access restricted, approved and logged? | Y/N | 8.2, 8.3, 8.18 |
| C12 | Do you run background verification on employees and contractors before they get access? | Y/N | 6.1, 6.2 |
| C13 | How often is security awareness training given, to whom, and is there phishing simulation? | T | 6.3, 6.4 |
| C14 | Do staff work remotely or from personal devices? What controls apply? | T | 6.7, 7.9, 8.1 |
| C15 | Describe physical protection of offices and server rooms: access control, visitor handling, CCTV, clear desk. | T | 7.1, 7.2, 7.3, 7.4, 7.7 |
| C16 | Where do your systems run? (on premises, colocation, public cloud, SaaS only) | M | 5.23, 7.5, 7.11, 8.14 |
| C17 | How are endpoints protected and patched, and how often do you scan for vulnerabilities? | T | 8.1, 8.7, 8.8, 8.9 |
| C18 | Are backups taken, kept offsite and restore-tested? State the frequency and the date of the last test. | T | 8.13, 5.30 |
| C19 | Do you have business continuity and disaster recovery plans with defined recovery time and recovery point objectives, tested in the last 12 months? | Y/N | 5.29, 5.30, 8.14 |
| C20 | Are logs collected centrally and monitored? (SIEM, retention period, time synchronisation) | T | 8.15, 8.16, 8.17 |
| C21 | Is there an incident response plan with a reporting channel? What incidents occurred in the last 24 months? | T | 5.24, 5.25, 5.26, 5.27, 5.28, 6.8 |
| C22 | How is the network protected? (firewalls, segmentation, VPN, web filtering) | T | 8.20, 8.21, 8.22, 8.23 |
| C23 | Is data encrypted at rest and in transit, and how are keys managed? | T | 8.24 |
| C24 | How do you assess and manage suppliers: inventory, due diligence, security clauses in contracts, periodic review? | T | 5.19, 5.20, 5.21, 5.22 |
| C25 | Do you develop software or build and configure systems in-house? | Y/N | 5.8, 8.25 to 8.30 |
| C26 | Do you keep a register of legal, regulatory and customer contractual security requirements? | Y/N | 5.31, 5.32, 5.36 |
| C27 | Is there an internal audit programme and a periodic management review of security? | Y/N | 5.35, 5.36 |
| C28 | How is data deleted, and how are storage media and devices securely disposed of or reused? | T | 7.10, 7.14, 8.10 |
| C29 | Is there a formal change management process, with separate development, test and production environments? | Y/N | 8.19, 8.31, 8.32 |
| C30 | Which certifications or audits do you hold or plan? (SOC 2, ISO 27001, PCI DSS, HIPAA, other) Any open findings? | T | 5.35, 5.36 |
| C31 | Are there rules on acceptable use of assets, return of assets at exit and documented operating procedures? | Y/N | 5.10, 5.11, 5.37, 6.5 |
| C32 | Do you use threat intelligence and keep contact with authorities and security communities? | Y/N | 5.5, 5.6, 5.7 |
| C33 | How are equipment siting, power/utility redundancy, and network cabling protected against physical damage or interception in server rooms and offices? | T | 7.8, 7.11, 7.12, 7.13 |
| C34 | During internal or external audit testing on operational systems, how are audit tests planned, scoped and agreed to prevent disruption? | T | 8.34 |
| C35 | Are employees, contractors and suppliers bound by signed confidentiality or non-disclosure agreements, and are those agreements reviewed periodically? | Y/N | 6.6 |

## Module AI: AI governance (ISO/IEC 42001)
Asked when AI01 is anything other than none.

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| AI01 | Which describes your role? (we develop AI systems, we provide AI to others, we deploy third-party AI in our operations, staff use AI tools internally, none) | M | A.3.2, A.10.2 |
| AI02 | List every AI system in use or development with its purpose, owner, vendor and status. | T | A.4.2, A.4.4, A.6.2.2 |
| AI03 | Is there an approved AI policy, aligned with your security, privacy and ethics policies and reviewed on a schedule? | Y/N | A.2.2, A.2.3, A.2.4 |
| AI04 | Who is accountable for AI governance? Is there a committee or a channel where staff can raise concerns about AI? | T | A.3.2, A.3.3 |
| AI05 | Do you assess the impact of each AI system on individuals, groups and society before deployment, and document the result? | Y/N | A.5.2, A.5.3, A.5.4, A.5.5 |
| AI06 | Do any AI systems make or support decisions about people (hiring, credit, health, education, safety, access to services)? | Y/N | A.5.4, A.6.1.2, A.9.4 |
| AI07 | What data is used to train, tune or prompt your systems? State sources, licensing, personal or sensitive content and provenance records. | T | A.4.3, A.7.2, A.7.3, A.7.5 |
| AI08 | What checks cover data quality, bias and preparation before data is used? | T | A.7.4, A.7.6 |
| AI09 | Describe the model lifecycle: requirements, design documentation, verification and validation, release approval. | T | A.6.1.3, A.6.2.2, A.6.2.3, A.6.2.4, A.6.2.5 |
| AI10 | How are deployed systems monitored for drift, performance and harm, and are event logs retained? | T | A.6.2.6, A.6.2.8 |
| AI11 | Is technical documentation kept, and do users receive information on capabilities, limits and how to interpret outputs? | Y/N | A.6.2.7, A.8.2, A.8.5 |
| AI12 | Which third-party models, APIs or datasets do you rely on? How are they assessed, and who is responsible for what under the contract? | T | A.4.4, A.10.2, A.10.3, A.10.4 |
| AI13 | Is there a process to report AI incidents or concerns to customers, regulators and other interested parties? | Y/N | A.8.3, A.8.4 |
| AI14 | Do staff have rules on acceptable use of generative AI tools, including what data may be entered? | Y/N | A.9.2, A.9.3, A.9.4 |
| AI15 | Is human oversight defined for AI-assisted decisions, and are AI staff trained and competent? | T | A.4.6, A.9.2 |
| AI16 | What computing, tooling and system resources do AI systems use, and are they documented? | T | A.4.4, A.4.5 |
| AI17 | Are objectives set for responsible development and use of AI, such as fairness, transparency, safety and privacy? | T | A.6.1.2, A.9.3 |

## Module P: Privacy and regulation (India first, other countries by selection)

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| P01 | Which countries are your customers, employees and data subjects in? | M | 5.31, 5.34 |
| P02 | Do you process digital personal data of individuals in India? | Y/N | 5.31, 5.34 |
| P03 | Which categories of personal data do you handle? (identity, contact, financial, health, biometric, location, children, employee, other) | M | 5.12, 5.34, 8.11 |
| P04 | Do you decide why and how data is processed, act as a processor for others, or both? Which processors do you appoint? | S | 5.19, 5.20, 5.34 |
| P05 | How do you give notice and obtain consent? (languages, consent records, how withdrawal works) | T | 5.34 |
| P06 | Do you process data of children under 18? How is parental consent verified? | Y/N | 5.34 |
| P07 | How do you handle requests to access, correct or erase data, and complaints? Is a grievance contact published, and what are your response times? | T | 5.31, 5.34 |
| P08 | Is there a retention schedule, and is data erased when its purpose ends? | Y/N | 5.33, 8.10 |
| P09 | What is your breach response process, including notice to the regulator, to affected individuals and to CERT-In? | T | 5.5, 5.24, 5.25, 5.26, 5.31 |
| P10 | What is the volume and sensitivity of personal data held? Do you have a data protection officer, impact assessments and independent audits? | T | 5.34, 5.35 |
| P11 | Where is personal data stored or accessed from? Are there transfers outside India or to other restricted regions? | T | 5.14, 5.23, 5.34 |
| P12 | Which sector regulators apply? (RBI, SEBI, IRDAI, health authorities, telecom, energy, other) | M | 5.31, 5.36 |
| P13 | Do you have an establishment in, or offer goods or services to people in, the EU, UK or other regulated regions? | Y/N | 5.31, 5.34 |
| P14 | Do you maintain records of processing activities or a data map? | Y/N | 5.9, 5.34 |
| P15 | If AI systems process personal data, are the legal basis and transparency for that use documented? (show if AI module is on) | Y/N | 5.34, A.7.2, A.8.5 |

## Module MFG: Manufacturing

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| MFG01 | List plants and sites, and the type of production (discrete, process, batch, contract manufacturing). | T | Clause 4.3, 7.1 |
| MFG02 | Do you operate industrial control systems (SCADA, PLC, DCS)? Name the vendors. | Y/N | 8.9, 8.20 |
| MFG03 | Is the plant network separated from the office network? Do vendors have remote access to machines, and how is it controlled? | T | 5.19, 8.5, 8.22 |
| MFG04 | Are plant assets inventoried? How are patching and unsupported legacy machines handled? | T | 5.9, 8.8, 8.9, 8.19 |
| MFG05 | Do you hold customer designs, drawings, formulas or tooling data? How are they protected and shared with suppliers? | T | 5.12, 5.14, 5.32, 8.3, 8.12 |
| MFG06 | Do you ship connected products or firmware? How are updates and vulnerabilities handled? | Y/N | 8.25, 8.28, 8.29 |
| MFG07 | What security requirements do you set for tier-1 suppliers, and do they connect through EDI or portals? | T | 5.19, 5.20, 5.21, 5.22 |
| MFG08 | How long can production stop before major loss? Which fallback procedures exist for the plant? | T | 5.29, 5.30, 7.11 |
| MFG09 | How is the shop floor protected: controlled zones, contractor access, USB and portable media? | T | 7.2, 7.6, 7.10, 8.1 |
| MFG10 | Which customer or industry audits apply? (IEC 62443, TISAX, customer supplier audits) | T | 5.31, 5.36 |
| MFG11 | Do you use biometric attendance or collect personal data of contract labour? | Y/N | 5.34, 6.1 |
| MFG12 | Is AI used in production, quality inspection or predictive maintenance? | Y/N | A.5.4, A.6.2.4, A.6.2.6 |

## Module AGR: Agriculture and agritech

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| AGR01 | Which activities apply? (crop, dairy, poultry, input supply, food processing, agritech platform, cooperative or FPO) | M | Clause 4.3 |
| AGR02 | What farmer or beneficiary data do you hold? (identity, land records, bank details, location, crop data) How many records? | T | 5.12, 5.34, 8.11 |
| AGR03 | Do you use sensors, drones, irrigation controllers or machinery telematics? How are devices managed and updated? | T | 7.9, 8.1, 8.9, 8.20 |
| AGR04 | Which satellite, weather or market data providers and APIs do you rely on? | T | 5.19, 5.21, A.7.3 |
| AGR05 | Do field staff use mobile devices offline in low-connectivity areas? What happens if a device is lost? | T | 5.11, 7.9, 8.1, 8.24 |
| AGR06 | Do you handle payments, subsidy transfers, credit or insurance claims for farmers? | Y/N | 5.31, 5.34, 8.24 |
| AGR07 | How do you keep traceability and food-safety records intact? (FSSAI, export, organic certification) | T | 5.31, 5.33, 8.15 |
| AGR08 | Do you run cold chains or warehouses with monitoring? How do you cope with seasonal peaks? | T | 5.30, 7.11, 8.6 |
| AGR09 | Which cooperatives, aggregators or partners can access your data, and under what agreements? | T | 5.14, 5.19, 5.20, 5.34 |
| AGR10 | Do agents or staff fill forms on behalf of farmers? How is consent given in local languages and low-literacy settings? | T | 5.34, 6.3 |
| AGR11 | Is AI used for crop advisory, yield or price prediction, pest detection or credit scoring? | Y/N | A.5.4, A.7.4, A.8.2 |

## Module HLT: Healthcare and life sciences

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| HLT01 | Facility type? (hospital, clinic, diagnostics, pharma, telemedicine, health-tech, insurer or TPA) | M | Clause 4.3 |
| HLT02 | Which clinical systems do you run? (EHR or EMR, imaging, lab) Who are the vendors? | T | 5.9, 5.19, 8.13 |
| HLT03 | Which health data categories do you hold, including genetic, mental health or reproductive data? Who may access them? | T | 5.12, 5.34, 8.3 |
| HLT04 | Are medical devices connected to the network? How are they patched and isolated? | T | 8.1, 8.8, 8.22 |
| HLT05 | Is there emergency (break-glass) access, and are record views audited? | Y/N | 5.15, 5.18, 8.15 |
| HLT06 | Do you offer telemedicine, patient apps or e-pharmacy? | Y/N | 5.34, 8.24, 8.26 |
| HLT07 | With whom do you share patient data? (insurers, labs, government health platforms) | T | 5.14, 5.31, 5.34 |
| HLT08 | Do you run research or clinical trials? How is data de-identified? | T | 5.34, 8.11, 8.33 |
| HLT09 | What are the downtime procedures for critical care, and is backup power tested? | T | 5.30, 7.11 |
| HLT10 | Which healthcare rules apply? (clinical establishment rules, NABH, telemedicine guidelines, HIPAA for US clients) | T | 5.31, 5.36 |
| HLT11 | Is AI used for diagnostic support, triage or imaging analysis? | Y/N | A.5.4, A.6.2.4, A.8.2, A.9.4 |

## Module FIN: Banking, financial services and fintech

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| FIN01 | Licence or activity? (bank, NBFC, payment aggregator, broker, insurer, lending app, wealth platform) | M | Clause 4.3 |
| FIN02 | Which regulator mandates apply? (RBI, SEBI, IRDAI, PCI DSS) What is the audit status? | T | 5.31, 5.36 |
| FIN03 | Is cardholder or payment data in scope? Is tokenisation used? | T | 5.12, 8.12, 8.24 |
| FIN04 | How are transactions monitored for fraud, and how is log integrity assured? | T | 8.15, 8.16 |
| FIN05 | How do you run customer onboarding and eKYC, and where is KYC data stored? | T | 5.12, 5.34 |
| FIN06 | Which payment gateways, credit bureaus, cloud and outsourced providers do you depend on? Do you keep an outsourcing register? | T | 5.19, 5.21, 5.22, 5.23 |
| FIN07 | How is privileged access to core systems controlled? (maker-checker, segregation of duties) | T | 5.3, 5.18, 8.2 |
| FIN08 | What are your recovery objectives, DR drill results and concentration risks on providers? | T | 5.29, 5.30, 8.14 |
| FIN09 | Which secure development practices apply? (application penetration tests, mobile app protection, bug bounty) | T | 8.25, 8.26, 8.28, 8.29 |
| FIN10 | What are your incident reporting duties and timelines to regulators and CERT-In? | T | 5.5, 5.24, 5.26 |
| FIN11 | Are models used for credit scoring, underwriting or advice? How are fairness and explainability checked? | Y/N | A.5.4, A.6.2.4, A.7.4, A.8.2 |

## Module SAAS: IT services and software (SaaS)

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| SAAS01 | Service model? (SaaS, IT services, managed services, consulting) Is the platform multi-tenant? | S | Clause 4.3, 8.22 |
| SAAS02 | Which cloud providers and regions host the service? How is shared responsibility documented? | T | 5.23 |
| SAAS03 | How is customer data separated between tenants, and do you promise data residency? | T | 5.34, 8.3, 8.22 |
| SAAS04 | Which secure development practices apply? (code review, SAST, DAST, dependency scanning, secrets management, protected branches) | T | 8.4, 8.25, 8.28, 8.29 |
| SAAS05 | Are development, test and production separated? What data is used for testing? | T | 8.31, 8.33 |
| SAAS06 | How do engineers get production access? (just-in-time, break-glass, review) | T | 5.18, 8.2 |
| SAAS07 | How is the CI/CD pipeline secured, including infrastructure as code and container scanning? | T | 8.9, 8.19, 8.32 |
| SAAS08 | Which customer commitments exist? (SLAs, security addenda, data processing agreements, shared pen test or SOC 2 reports) | T | 5.20, 5.31, 5.36 |
| SAAS09 | Do you deliver from offshore centres or on client-issued devices and networks? | T | 5.19, 6.7, 7.9 |
| SAAS10 | How do you communicate incidents to customers? (status page, breach notice timelines) | T | 5.26, A.8.4 |
| SAAS11 | Do you use generative AI in the product or in developer tooling? What data goes to model providers? | Y/N | A.7.3, A.9.2, A.10.3 |
| SAAS12 | How do you manage open-source licence compliance? | T | 5.32 |

## Module EDU: Education and training

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| EDU01 | Institution type? (school, college or university, coaching, edtech) Are learners under 18? | S | Clause 4.3, 5.34 |
| EDU02 | Which student information, learning management and exam platforms do you use, and who are the vendors? | T | 5.9, 5.19 |
| EDU03 | Which student data do you hold? (grades, attendance, health, biometrics, CCTV footage) | M | 5.12, 5.34 |
| EDU04 | How are parental consent and age verification handled for learners under 18? | T | 5.34 |
| EDU05 | How are exam integrity, question-paper confidentiality and online proctoring protected? | T | 5.12, 7.2, 8.3, 8.16 |
| EDU06 | How are campus networks, guest Wi-Fi, labs and personal devices separated and secured? | T | 7.2, 8.1, 8.20, 8.22 |
| EDU07 | Do you hold research data or IP under grant or partner conditions? How is it protected and shared? | T | 5.14, 5.32, 8.12 |
| EDU08 | How are accounts managed when staff and students join, change role or leave? | T | 5.16, 5.18, 6.5 |
| EDU09 | How are admissions, alumni and marketing data collected, and is consent recorded? | T | 5.34 |
| EDU10 | Is AI used for plagiarism detection, adaptive learning, chatbots or admissions scoring? | Y/N | A.5.4, A.8.2, A.9.2 |

## Module RET: Retail and e-commerce

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| RET01 | Which channels do you run? (stores, own website or app, marketplace, quick commerce) Which point-of-sale systems? | M | Clause 4.3, 5.9 |
| RET02 | How are card, UPI and other payments handled? Is PCI DSS in scope? Who are the gateways? | T | 5.19, 5.31, 8.24 |
| RET03 | What customer profile, loyalty, purchase and location data do you hold, and how is marketing consent recorded? | T | 5.34 |
| RET04 | How do you handle sale-season peaks, bot attacks and denial of service? | T | 5.30, 8.6, 8.20 |
| RET05 | How are store devices, POS terminals, store networks and CCTV patched and protected? | T | 7.4, 8.1, 8.8 |
| RET06 | Which sellers, delivery partners or franchisees access your systems or data? | T | 5.15, 5.19 |
| RET07 | Which third-party scripts, trackers and analytics run on your website or app? | T | 5.21, 5.34 |
| RET08 | How do customer support staff access customer data, and are calls recorded? | T | 5.34, 8.3 |
| RET09 | Which ERP, inventory and warehouse systems exchange data, and how is the exchange secured? | T | 5.9, 5.14 |
| RET10 | Is AI used for recommendations, dynamic pricing or customer chatbots? | Y/N | A.5.4, A.6.2.6, A.8.2 |

## Module LOG: Logistics and transport

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| LOG01 | Which modes do you run? (road, rail, air, sea, warehousing, courier) What is the fleet size? | M | Clause 4.3 |
| LOG02 | Which transport and warehouse management systems, fleet telematics, GPS trackers and driver apps are used? | T | 5.9, 8.1, 8.15 |
| LOG03 | What shipment and consignee personal data do you hold, including proof-of-delivery images? | T | 5.12, 5.34 |
| LOG04 | How are warehouses protected: access control, CCTV, handheld scanners, RFID? | T | 7.2, 7.4, 8.1 |
| LOG05 | Do subcontracted carriers, drivers or gig workers access your systems? How are they vetted? | T | 5.15, 5.19, 6.1 |
| LOG06 | Which customs, port or government portals and e-documents do you integrate with? | T | 5.14, 5.31 |
| LOG07 | What is the fallback if tracking or booking systems go down? | T | 5.29, 5.30 |
| LOG08 | How are cargo tampering and theft detected? (IoT seals, tracking integrity) | T | 7.9, 8.16 |
| LOG09 | Do you use in-vehicle cameras or driver monitoring? How is employee privacy handled? | Y/N | 5.34, 6.2 |
| LOG10 | Is AI used for route optimisation, demand forecasting or driver behaviour analytics? | Y/N | A.5.4, A.6.2.6, A.9.4 |

## Module ENR: Energy and utilities

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| ENR01 | Which activity applies? (generation, transmission, distribution, oil and gas, renewables) Is any asset designated as critical infrastructure? | M | Clause 4.3, 5.31 |
| ENR02 | Which OT, SCADA and smart-meter systems exist? How are they segmented and accessed remotely? | T | 5.19, 8.20, 8.22 |
| ENR03 | How do safety systems and fail-safe design interact with security controls? | T | 5.29, 8.9 |
| ENR04 | What consumer data do smart meters and billing systems hold? | T | 5.12, 5.34 |
| ENR05 | Which regulators and mandatory reporting duties apply? (sector regulator, national critical infrastructure agencies, CERT-In) | T | 5.5, 5.26, 5.31 |
| ENR06 | How are remote or unmanned sites protected and monitored? | T | 7.1, 7.4, 7.9 |
| ENR07 | How is vendor and OEM maintenance access controlled, and how are long-lived legacy assets patched or isolated? | T | 5.19, 5.22, 8.8 |
| ENR08 | What are the black-start and disaster recovery arrangements, and how are control rooms and data centres powered? | T | 5.30, 7.11 |
| ENR09 | Do you take part in threat-intelligence sharing and run exercises? | Y/N | 5.6, 5.7 |
| ENR10 | Is AI used for load forecasting, predictive maintenance or anomaly detection? | Y/N | A.5.5, A.6.2.4, A.6.2.6 |

## Module GOV: Government and public sector

| ID | Question | Type | Maps to |
| --- | --- | --- | --- |
| GOV01 | Which level are you? (central, state, local body, public-sector unit, agency) Which citizen-facing services do you run? | T | Clause 4.3 |
| GOV02 | Which government mandates apply? (hosting and cloud empanelment rules, CERT-In empanelled audits, web guidelines, security policies) | T | 5.31, 5.36 |
| GOV03 | What citizen data do you hold, and which national ID, document-locker or payment integrations are used? Which legal exemptions do you rely on? (review with counsel) | T | 5.31, 5.34 |
| GOV04 | How are files classified, and how do you handle records retention and information requests? | T | 5.12, 5.33 |
| GOV05 | Which legacy systems and system integrators exist, and what access do integrators hold? | T | 5.19, 8.8 |
| GOV06 | Where is infrastructure hosted? (own data centre, shared government data centre, empanelled cloud) | M | 5.23, 7.11 |
| GOV07 | How are insider risk, staff transfers and contractual staff access managed? | T | 5.18, 6.1, 6.5 |
| GOV08 | How are public portals protected against outages, denial of service and defacement? | T | 8.6, 8.16, 8.20 |
| GOV09 | Which continuity plans cover emergencies and disasters? | T | 5.29, 5.30 |
| GOV10 | Is AI used in public services (eligibility, grievance triage, surveillance, facial recognition)? | Y/N | A.5.4, A.5.5, A.9.4 |
