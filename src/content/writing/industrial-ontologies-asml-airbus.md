---
title: "What industrial ontologies actually do: evidence from ASML and Airbus"
description: "A primary-source map of how ASML and Airbus use formal domain models, ontologies, knowledge graphs, simulation, and ML/DL across engineering and operations."
pubDate: "2026-12-13"
draft: true
kind: "analysis"
evidence:
  - "official ASML software and research-career pages"
  - "peer-reviewed and conference literature on ASML model-driven engineering and computational lithography"
  - "Airbus/OntoCommons demonstrator documentation"
  - "peer-reviewed Airbus ontology-based engineering work"
  - "official Airbus Skywise material and vendor-reported deployment evidence"
topics:
  - "Industrial Ontologies"
  - "Knowledge Graphs"
  - "Model-Based Systems Engineering"
  - "Computational Lithography"
  - "Machine Learning"
  - "AI Agents"
abstract: "ASML and Airbus do not treat ontology as a generic documentation layer or as a synonym for anomaly detection. The public evidence shows two different but complementary uses. ASML exposes a model-driven engineering and computational-lithography pattern: formal domain models, simulator/solver infrastructure, ML surrogates, and process-control software. Airbus exposes an explicit ontology/knowledge-graph pattern: formalized engineering knowledge for manufacturing-system design, plus a standardized operational data model in Skywise. The useful lesson for agent systems is that ontology is machine-checkable operational context: it constrains retrieval, action validity, simulation, verification, and post-training evidence."
limitations:
  - "This is a primary-source synthesis, not insider knowledge of either company's proprietary implementation."
  - "ASML public material emphasizes model-driven engineering, computational lithography, metrology, and control more than semantic-web-style ontology; this article does not claim that ASML internally uses the same ontology stack as Airbus."
  - "Some deployment outcomes, especially Palantir's A350 delivery impact, are vendor-reported and should not be treated as independent measurements."
  - "The semiconductor discussion is limited to equipment, manufacturing operations, computational models, and software infrastructure. It is not about semiconductor device physics or materials research."
references:
  - title: "ASML — Software"
    url: "https://www.asml.com/en/technology/software"
  - title: "ASML Fellow Larry Luo — AI in computational lithography"
    url: "https://www.asml.com/en/technology/how-we-innovate/fellows/larry-luo"
  - title: "Model-based specification, analysis and synthesis of servo controllers for lithoscanners"
    url: "https://dl.acm.org/doi/pdf/10.1145/2508443.2508453"
  - title: "Evolution specification evaluation in industrial MDSE ecosystems"
    url: "https://pure.tue.nl/ws/portalfiles/portal/3757969/390954927658277.pdf"
  - title: "Full-chip application of machine learning SRAFs on DRAM case using auto pattern selection"
    url: "https://doi.org/10.1117/12.2524051"
  - title: "OntoCommons — Airbus design and manufacturing demonstrator"
    url: "https://ontocommons.eu/demonstrators/airbus-design-and-manifacturing"
  - title: "An Ontology-based Engineering system to support aircraft manufacturing system design"
    url: "https://doi.org/10.1016/j.jmsy.2023.02.012"
  - title: "Airbus launches Skywise"
    url: "https://www.airbus.com/en/newsroom/press-releases/2017-06-airbus-launches-skywise-aviations-open-data-platform"
  - title: "Skywise — big data platform as a foundation of airline predictive and health monitoring"
    url: "https://papers.phmsociety.org/index.php/phmap/article/download/3722/2187"
  - title: "Palantir — Airbus impact statement"
    url: "https://www.palantir.com/impact/airbus/"
---

## The wrong question

“How do manufacturers use AI for anomaly detection?” is too narrow to explain what serious industrial organizations are doing. Anomaly detection is one model family inside a much larger system. The harder problem is that industrial data and industrial actions are meaningless without structure: what equipment is being discussed, which configuration it is in, what process or recipe is running, which requirements apply, which maintenance state it is in, and what interventions are physically or procedurally valid.

ASML and Airbus are useful comparison cases because they represent two visible ends of that structure problem.

- **ASML** publicly emphasizes model-driven engineering, scanner control, metrology, computational lithography, simulation, and ML acceleration. Its public evidence is strongest around formal engineering models and physics-adjacent ML, not around semantic-web ontology branding.
- **Airbus** publicly documents explicit ontology and knowledge-graph use in two places: manufacturing-system design and the Skywise operational data platform.

The distinction matters. “Ontology” in serious industrial settings is not a folder of definitions. It is a formal model of entities, relationships, constraints, decisions, and operational state that software can use.

## ASML: formal models first, ML where physics and computation hurt

ASML's own software page divides the software problem into embedded control, scanner metrology, application software for calibration/diagnostics/evaluation/automation, computational lithography, machine learning, and high-volume manufacturing data. Three details are important.

First, ASML says its lithography systems are controlled by millions of lines of embedded software and that it increasingly relies on **model-driven engineering**. This is not just object-oriented software design. The published lithoscanner control work describes domain-specific languages for the control application, hardware platform, and mapping between them. Those models are used for analysis, synthesis of efficient real-time C code, startup initialization, and scheduling. In other words, the domain model is executable engineering infrastructure, not documentation.

Second, scanner metrology is a control and compensation problem. ASML describes measuring and compensating for sub-nanometer inaccuracies caused by material imperfections, temperature fluctuations, and atmospheric pressure changes. That is not “detect an anomaly and send an alert.” It is measurement, state estimation, model-based correction, and coordination of mechatronic components under tight physical constraints.

Third, ASML uses ML where the computational cost or model complexity of the physics becomes a bottleneck. Computational lithography predicts how the patterning process deforms structures as dimensions shrink. Rigorous physical models exist, but full-chip simulation and optimization are expensive. ASML says machine learning can speed up simulation and manufacturing processes while improving accuracy and consistency, and can better use high-volume manufacturing data for process control.

The most concrete public example is computational lithography rather than factory monitoring. ASML describes the Brion Newron model as a deep-learning-based OPC solution meeting production quality requirements. The SPIE Newron SRAF work gives more detail: a deep convolutional neural network is trained using target images and continuous-transmission-mask images optimized by the Tachyon inverse mask optimization engine; representative patterns are selected for training; the trained network generates sub-resolution assist features at full-chip speed; then Tachyon OPC+ corrects main and assist features together. In a DRAM contact-hole layer experiment, the paper reports a 24% depth-of-focus improvement over a rule-based SRAF baseline, validated on wafer.

That is the correct mental model for ASML-style ML/DL: **deep learning as a surrogate or accelerator inside a physics-constrained inverse-design workflow**. It is not a generic classifier bolted onto sensor streams.

## What an ASML ML/DL PhD is plausibly working on

Public ASML material and job postings point to several concrete research areas:

- **Computational lithography inverse problems.** OPC
