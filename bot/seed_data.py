"""Idempotent seed catalog of legally accessible research education resources."""

from __future__ import annotations

from bot.database import Database

CATEGORIES = [
    # BOOKS (4 categories with complete requested subtopic roadmaps)
    (
        "book",
        "methodology",
        "Research Methodology",
        "Open-access guides on study design, protocols, ethics, sampling, scientific writing, and citations.",
        (
            "Core Topics Covered:\n"
            "• Introduction to scientific research\n"
            "• Research designs and approaches\n"
            "• Quantitative and qualitative research\n"
            "• Cross-sectional, case-control & cohort studies\n"
            "• Experimental & randomized controlled trials (RCTs)\n"
            "• Literature reviews and systematic reviews\n"
            "• Research questions and hypotheses & PICO framework\n"
            "• Sampling techniques & sample size determination\n"
            "• Data collection methods & research protocols\n"
            "• Scientific writing, thesis & dissertation preparation\n"
            "• Research ethics and informed consent\n"
            "• Referencing and citation styles (APA, Vancouver)"
        ),
        1,
    ),
    (
        "book",
        "biostatistics",
        "Biostatistics",
        "Open textbooks covering descriptive/inferential statistics, hypothesis testing, and regression.",
        (
            "Core Topics Covered:\n"
            "• Descriptive & inferential statistics\n"
            "• Measures of central tendency & dispersion\n"
            "• Probability distributions & normal distribution\n"
            "• Hypothesis testing, p-values & confidence intervals\n"
            "• Type I and Type II errors & statistical significance\n"
            "• Correlation and regression\n"
            "• Parametric and non-parametric tests\n"
            "• Chi-square test, t-tests & ANOVA\n"
            "• Sample size calculations"
        ),
        2,
    ),
    (
        "book",
        "epidemiology",
        "Epidemiology",
        "Official public health and applied epidemiology references from CDC and academic publishers.",
        (
            "Core Topics Covered:\n"
            "• Principles of epidemiology & disease frequency\n"
            "• Incidence and prevalence; mortality and morbidity\n"
            "• Measures of association: relative risk, odds ratio, attributable risk\n"
            "• Disease surveillance & outbreak investigation\n"
            "• Screening tests: sensitivity, specificity, PPV & NPV\n"
            "• Bias and confounding\n"
            "• Levels of prevention & social determinants of health"
        ),
        3,
    ),
    (
        "book",
        "data_analysis",
        "Data Analysis",
        "Free, official manuals for R, Python, data cleaning, visualization, and statistical interpretation.",
        (
            "Core Topics Covered:\n"
            "• Introduction to data analysis & data coding\n"
            "• Data cleaning, management & interpretation\n"
            "• SPSS, R programming, Python for research, Microsoft Excel & STATA\n"
            "• Data visualization, tables & graphical presentation\n"
            "• Interpretation of statistical outputs"
        ),
        4,
    ),
    # EDUCATIONAL VIDEOS (8 categories)
    ("video", "methodology", "Research Methodology", "Study designs, hypotheses, PICO, sampling, and ethics.", "", 1),
    ("video", "biostatistics", "Biostatistics", "Intuitive explanations of p-values, CIs, t-tests, ANOVA, and regression.", "", 2),
    ("video", "epidemiology", "Epidemiology", "Disease measures, outbreak investigation, bias, and screening.", "", 3),
    ("video", "data_analysis", "Data Analysis", "Cleaning, visualizing, and interpreting health datasets.", "", 4),
    ("video", "spss", "SPSS Tutorials", "Step-by-step IBM SPSS analysis walkthroughs.", "", 5),
    ("video", "r_programming", "R Programming", "Reproducible health research workflows in R and tidyverse.", "", 6),
    ("video", "scientific_writing", "Scientific Writing", "Manuscript structure, IMRaD, reporting guidelines, and peer review.", "", 7),
    ("video", "systematic_reviews", "Systematic Reviews & Meta-analysis", "PRISMA, RevMan, bias assessment, and meta-analysis.", "", 8),
    # RESEARCH ARTICLES (8 categories)
    ("article", "original_research", "Original Research Articles", "Primary peer-reviewed studies reporting new findings.", "", 1),
    ("article", "systematic_reviews", "Systematic Reviews", "Structured syntheses of all relevant evidence on a question.", "", 2),
    ("article", "meta_analyses", "Meta-analyses", "Quantitative pooling of effect estimates across studies.", "", 3),
    ("article", "case_reports", "Case Reports", "Detailed clinical reports of rare or instructive cases.", "", 4),
    ("article", "clinical_trials", "Clinical Trials", "Prospective interventional trials and RCT registries.", "", 5),
    ("article", "public_health", "Public Health Research", "Population health policy, prevention, and WHO reports.", "", 6),
    ("article", "epidemiological", "Epidemiological Studies", "Observational cohort, case-control, and surveillance research.", "", 7),
    ("article", "medical_research", "Medical Research", "Cross-disciplinary open-access biomedical literature.", "", 8),
    # RESEARCH TOOLS (6 categories)
    ("tool", "reference_management", "Reference Management", "Organize citations and generate APA/Vancouver bibliographies.", "", 1),
    ("tool", "statistical_analysis", "Statistical Analysis", "Core software for biostatistics and data modeling.", "", 2),
    ("tool", "literature_search", "Literature Search", "Discover peer-reviewed evidence and citation graphs.", "", 3),
    ("tool", "systematic_review_tools", "Systematic Review Tools", "Screening, PRISMA reporting, and meta-analysis apps.", "", 4),
    ("tool", "writing_plagiarism", "Research Writing & Plagiarism", "Drafting, LaTeX typesetting, reporting, and integrity checks.", "", 5),
    ("tool", "calculators", "Sample Size & Stat Calculators", "Online calculators for sample size, OR, RR, CI, and power.", "", 6),
]

RESOURCES = [
    # ---------------- BOOKS: Research Methodology ----------------
    {
        "type": "book",
        "slug": "methodology",
        "title": "Health Research Methodology (2nd Edition)",
        "author": "World Health Organization (WHO WPRO)",
        "year": "2001",
        "desc": "Comprehensive WHO training manual covering research design, sampling, ethics, protocol writing, questionnaires, and scientific reporting.",
        "features": "Study design, sampling, ethics, informed consent, protocols, quantitative & qualitative methods",
        "url": "https://iris.who.int/items/0765fa3d-af1d-43b3-bb36-6576e88a7871",
        "tags": "who methodology protocol ethics sampling design qualitative quantitative thesis",
    },
    {
        "type": "book",
        "slug": "methodology",
        "title": "A Practical Guide for Health Researchers",
        "author": "World Health Organization (WHO EMRO)",
        "year": "2004",
        "desc": "Step-by-step handbook guiding health students from formulating research questions and PICO through analysis and manuscript writing.",
        "features": "Research questions, hypotheses, PICO, data collection, scientific writing, Vancouver referencing",
        "url": "https://www.who.int/publications/m/item/a-practical-guide-for-health-researchers",
        "tags": "who pico hypotheses data collection scientific writing thesis dissertation",
    },
    {
        "type": "book",
        "slug": "methodology",
        "title": "Cochrane Handbook for Systematic Reviews of Interventions",
        "author": "Cochrane Collaboration",
        "year": "2024",
        "desc": "Official gold-standard manual for planning, conducting, assessing risk of bias, and reporting systematic reviews and meta-analyses.",
        "features": "Systematic reviews, literature search, meta-analysis, risk of bias, RCT appraisal",
        "url": "https://www.cochrane.org/training/cochrane-handbook",
        "tags": "cochrane systematic review meta-analysis literature review rct bias",
    },
    {
        "type": "book",
        "slug": "methodology",
        "title": "Research Methods in Psychology (4th American Edition)",
        "author": "Paul C. Price, Rajiv S. Jhangiani, I-Chant A. Chiang, et al.",
        "year": "2019",
        "desc": "Open-access textbook explaining experimental, correlational, survey, and qualitative designs, ethics, and APA citation style.",
        "features": "Quantitative, qualitative, experimental design, APA style, measurement validity, ethics",
        "url": "https://kpu.pressbooks.fun/researchmethodsined4/",
        "tags": "apa open textbook research design experimental ethics validity",
    },
    # ---------------- BOOKS: Biostatistics ----------------
    {
        "type": "book",
        "slug": "biostatistics",
        "title": "OpenIntro Statistics (4th Edition)",
        "author": "David Diez, Mine Çetinkaya-Rundel, Christopher Barr",
        "year": "2019",
        "desc": "Rigorous, free PDF textbook covering descriptive statistics, probability, normal distribution, inference, ANOVA, chi-square, and regression.",
        "features": "Central tendency, dispersion, p-values, CIs, t-tests, ANOVA, chi-square, regression",
        "url": "https://www.openintro.org/book/os/",
        "tags": "openintro statistics probability p-value confidence interval regression anova t-test chi-square",
    },
    {
        "type": "book",
        "slug": "biostatistics",
        "title": "Statistics at Square One",
        "author": "T.D.V. Swinscow & M.J. Campbell (BMJ)",
        "year": "2009",
        "desc": "Classic concise medical statistics primer written for clinicians and health researchers, bridging study design and diagnostic tests.",
        "features": "Type I/II errors, statistical significance, correlation, non-parametric tests, survival",
        "url": "https://www.bmj.com/about-bmj/resources-readers/publications/statistics-square-one",
        "tags": "bmj medical biostatistics clinical non-parametric hypothesis testing",
    },
    {
        "type": "book",
        "slug": "biostatistics",
        "title": "Introductory Statistics 2e",
        "author": "Barbara Illowsky & Susan Dean (OpenStax)",
        "year": "2023",
        "desc": "Peer-reviewed open textbook with worked examples on probability distributions, sampling, confidence intervals, and hypothesis testing.",
        "features": "Descriptive & inferential stats, normal distribution, sampling, hypothesis testing",
        "url": "https://openstax.org/details/books/introductory-statistics-2e",
        "tags": "openstax descriptive inferential normal distribution sample size",
    },
    # ---------------- BOOKS: Epidemiology ----------------
    {
        "type": "book",
        "slug": "epidemiology",
        "title": "Principles of Epidemiology in Public Health Practice (3rd Ed.)",
        "author": "Centers for Disease Control and Prevention (CDC)",
        "year": "2012",
        "desc": "Official free CDC PDF covering disease frequency, incidence/prevalence, measures of association (RR, OR), surveillance, and outbreak investigation.",
        "features": "Incidence, prevalence, RR, OR, attributable risk, surveillance, outbreak investigation, screening",
        "url": "https://stacks.cdc.gov/view/cdc/6914/cdc_6914_DS1.pdf",
        "tags": "cdc epidemiology incidence prevalence odds ratio relative risk outbreak surveillance screening",
    },
    {
        "type": "book",
        "slug": "epidemiology",
        "title": "The Epidemiologist R Handbook",
        "author": "Neale Batra et al. (Applied Epi)",
        "year": "2021",
        "desc": "Free, community-built manual for applied epidemiologists covering outbreak analytics, transmission curves, tables, and survival analysis.",
        "features": "Outbreak curves, descriptive epidemiology, bias, demographic pyramids, R workflows",
        "url": "https://epirhandbook.com/en/",
        "tags": "epidemiology r outbreak surveillance bias confounding prevention",
    },
    {
        "type": "book",
        "slug": "epidemiology",
        "title": "CDC Stacks — Biostatistics & Epidemiology Collection",
        "author": "Centers for Disease Control and Prevention (CDC)",
        "year": "2024",
        "desc": "Official public-domain CDC self-study PDF covering epidemiologic measures, sensitivity/specificity, PPV/NPV, and bias.",
        "features": "Sensitivity, specificity, PPV, NPV, mortality, morbidity, cohort & case-control studies",
        "url": "https://stacks.cdc.gov/view/cdc/13178/cdc_13178_DS1.pdf",
        "tags": "cdc sensitivity specificity ppv npv mortality morbidity cohort case-control",
    },
    # ---------------- BOOKS: Data Analysis ----------------
    {
        "type": "book",
        "slug": "data_analysis",
        "title": "R for Data Science (2nd Edition)",
        "author": "Hadley Wickham, Mine Çetinkaya-Rundel, Garrett Grolemund",
        "year": "2023",
        "desc": "Gold-standard free online textbook teaching data import, tidying, cleaning, coding, transformation, and visualization in R.",
        "features": "Data cleaning, coding, tidyverse, visualization, ggplot2, reproducible reports",
        "url": "https://r4ds.hadley.nz/",
        "tags": "r data analysis cleaning coding visualization ggplot2",
    },
    {
        "type": "book",
        "slug": "data_analysis",
        "title": "Python Data Science Handbook",
        "author": "Jake VanderPlas",
        "year": "2022",
        "desc": "Free online handbook covering NumPy, pandas data management, matplotlib visualization, and statistical modeling in Python.",
        "features": "Python for research, pandas data cleaning, visualization, statistical outputs",
        "url": "https://jakevdp.github.io/PythonDataScienceHandbook/",
        "tags": "python pandas matplotlib data science research analysis",
    },
    {
        "type": "book",
        "slug": "data_analysis",
        "title": "Fundamentals of Data Visualization",
        "author": "Claus O. Wilke",
        "year": "2019",
        "desc": "Free complete manuscript on designing accurate, publication-ready tables, plots, error bars, and scientific figures.",
        "features": "Tables, graphical presentation, distributions, uncertainty, publication figures",
        "url": "https://clauswilke.com/dataviz/",
        "tags": "data visualization figures graphs tables interpretation",
    },
    # ---------------- VIDEOS (8 categories) ----------------
    {
        "type": "video",
        "slug": "methodology",
        "title": "Medical Research Lounge — Research & Medical Education",
        "author": "Medical Research Lounge (YouTube)",
        "year": "",
        "desc": "Dedicated YouTube channel covering medical research skills, study design, literature review, and academic guidance for health science students.",
        "url": "https://www.youtube.com/@medicalresearchlounge",
        "tags": "medical research lounge youtube methodology students research",
    },
    {
        "type": "video",
        "slug": "methodology",
        "title": "Global Health with Greg Martin — Epidemiology & Study Design",
        "author": "Dr. Greg Martin (YouTube)",
        "year": "",
        "desc": "Clear, structured lessons on study designs, RCTs, observational studies, global health research, and scientific appraisal.",
        "url": "https://www.youtube.com/@gregmartin",
        "tags": "methodology study design rct cohort case-control public health",
    },
    {
        "type": "video",
        "slug": "biostatistics",
        "title": "StatQuest with Josh Starmer — Statistics Fundamentals",
        "author": "StatQuest (YouTube)",
        "year": "",
        "desc": "Visual, beginner-friendly explanations of p-values, confidence intervals, t-tests, ANOVA, chi-square, and regression.",
        "url": "https://www.youtube.com/@statquest",
        "tags": "biostatistics statquest p-value regression anova t-test chi-square",
    },
    {
        "type": "video",
        "slug": "epidemiology",
        "title": "Global Health with Greg Martin — Applied Epidemiology",
        "author": "Dr. Greg Martin (YouTube)",
        "year": "",
        "desc": "Accessible tutorials on incidence, prevalence, odds ratios, relative risk, screening tests, and bias.",
        "url": "https://www.youtube.com/@gregmartin",
        "tags": "epidemiology odds ratio relative risk screening sensitivity specificity",
    },
    {
        "type": "video",
        "slug": "data_analysis",
        "title": "MarinStatsLectures — Health Research Statistics & Regression",
        "author": "Prof. Mike Marin, UBC (YouTube)",
        "year": "",
        "desc": "University lectures on descriptive summaries, bivariate testing, linear/logistic/Poisson regression, and survival analysis.",
        "url": "https://www.youtube.com/@marinstatlectures",
        "tags": "data analysis ubc regression logistic survival health research",
    },
    {
        "type": "video",
        "slug": "spss",
        "title": "Using SPSS — Official Video Playlist",
        "author": "UK Data Service (YouTube Playlist)",
        "year": "",
        "desc": "Institutional playlist walking through importing, coding, describing, and analyzing survey data in IBM SPSS.",
        "url": "https://www.youtube.com/playlist?list=PL4CC86349DEAEB64B",
        "tags": "spss tutorial statistics coding data cleaning",
    },
    {
        "type": "video",
        "slug": "spss",
        "title": "SPSS for Beginners — Full Course",
        "author": "freeCodeCamp (YouTube)",
        "year": "",
        "desc": "Complete hands-on course covering interface setup, descriptive tables, t-tests, ANOVA, correlation, and chi-square in SPSS.",
        "url": "https://www.youtube.com/watch?v=7hyn9NGxqec",
        "tags": "spss full course beginner t-test anova chi-square",
    },
    {
        "type": "video",
        "slug": "r_programming",
        "title": "MarinStatsLectures — R Programming Tutorials",
        "author": "Prof. Mike Marin, UBC (YouTube)",
        "year": "",
        "desc": "Step-by-step R tutorials for beginners covering data import, graphs, descriptive statistics, and hypothesis testing.",
        "url": "https://www.youtube.com/@marinstatlectures",
        "tags": "r programming rstudio tutorial statistics health",
    },
    {
        "type": "video",
        "slug": "scientific_writing",
        "title": "NLM PubMed Online Training & Literature Skills",
        "author": "U.S. National Library of Medicine (NLM)",
        "year": "",
        "desc": "Official training modules on structured literature searching, MeSH terms, and referencing scientific evidence.",
        "url": "https://www.nlm.nih.gov/oet/ed/pubmed/",
        "tags": "scientific writing pubmed mesh literature review nlm",
    },
    {
        "type": "video",
        "slug": "systematic_reviews",
        "title": "Cochrane Training — RevMan & Systematic Reviews",
        "author": "Cochrane Training (YouTube)",
        "year": "",
        "desc": "Official Cochrane playlists covering Introduction to RevMan, Methods Support Unit clinics, bias assessment, and meta-analysis.",
        "url": "https://www.youtube.com/@CochraneTraining",
        "tags": "cochrane revman systematic review meta-analysis bias prisma",
    },
    # ---------------- ARTICLES (8 categories, open-access curated entry points) ----------------
    {
        "type": "article",
        "slug": "original_research",
        "title": "PubMed Central (PMC) — Open-Access Original Research",
        "author": "NCBI / U.S. National Library of Medicine",
        "year": "Open Access",
        "desc": "Direct access to millions of peer-reviewed, free full-text original biomedical and clinical research articles.",
        "url": "https://pmc.ncbi.nlm.nih.gov/",
        "tags": "original research open access pmc full text biomedical",
    },
    {
        "type": "article",
        "slug": "systematic_reviews",
        "title": "Cochrane Database of Systematic Reviews",
        "author": "Cochrane Library",
        "year": "Ongoing",
        "desc": "Leading international repository of rigorous systematic reviews evaluating healthcare interventions and diagnostics.",
        "url": "https://www.cochranelibrary.com/",
        "tags": "systematic review cochrane evidence synthesis",
    },
    {
        "type": "article",
        "slug": "meta_analyses",
        "title": "PubMed — Free Full-Text Meta-Analyses Search",
        "author": "NCBI / PubMed",
        "year": "Live Index",
        "desc": "Pre-filtered PubMed query returning open-access meta-analyses. Combine with /pubmed to filter by any clinical topic.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/?term=meta-analysis%5Bpt%5D&filter=simsearch2.ffrft",
        "tags": "meta-analysis pubmed forest plot pooled estimate open access",
    },
    {
        "type": "article",
        "slug": "case_reports",
        "title": "PubMed — Open-Access Clinical Case Reports",
        "author": "NCBI / PubMed",
        "year": "Live Index",
        "desc": "Pre-filtered index of peer-reviewed, free full-text clinical case reports to study rare presentations and diagnostic reasoning.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/?term=case+reports%5Bpt%5D&filter=simsearch2.ffrft",
        "tags": "case report clinical care guidelines pubmed",
    },
    {
        "type": "article",
        "slug": "clinical_trials",
        "title": "PubMed — Randomized Controlled Trials (Open Access)",
        "author": "NCBI / PubMed",
        "year": "Live Index",
        "desc": "Open-access RCTs indexed in PubMed. Essential for practicing CONSORT critical appraisal.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/?term=randomized+controlled+trial%5Bpt%5D&filter=simsearch2.ffrft",
        "tags": "clinical trial rct consort pubmed interventional",
    },
    {
        "type": "article",
        "slug": "public_health",
        "title": "WHO Institutional Repository & Publications",
        "author": "World Health Organization",
        "year": "Ongoing",
        "desc": "Official guidelines, global health statistics, surveillance frameworks, and open-access public health policy briefs.",
        "url": "https://www.who.int/publications",
        "tags": "who public health guideline global health policy",
    },
    {
        "type": "article",
        "slug": "epidemiological",
        "title": "DOAJ — Directory of Open Access Epidemiology Journals",
        "author": "DOAJ",
        "year": "Ongoing",
        "desc": "Independent index of peer-reviewed, free-to-read epidemiology and population health journals worldwide.",
        "url": "https://doaj.org/",
        "tags": "doaj epidemiology cohort case-control open access journal",
    },
    {
        "type": "article",
        "slug": "medical_research",
        "title": "Google Scholar — Medical & Health Sciences",
        "author": "Google Scholar",
        "year": "Live Index",
        "desc": "Broad multidisciplinary search engine for tracking citations, h-indices, theses, and legal open-access PDFs.",
        "url": "https://scholar.google.com/",
        "tags": "google scholar medical research citations pdf",
    },
    # ---------------- TOOLS: Reference Management ----------------
    {
        "type": "tool",
        "slug": "reference_management",
        "title": "Zotero",
        "author": "Open-source Reference Manager",
        "desc": "Free, open-source tool to collect, organize, annotate, cite, and share research references.",
        "features": "One-click browser capture, APA/Vancouver styles, Word/LibreOffice/Google Docs plugin, free cloud sync",
        "url": "https://www.zotero.org/",
        "tutorial_url": "https://www.zotero.org/support/quick_start_guide",
        "tags": "zotero citation reference manager apa vancouver bibliography",
    },
    {
        "type": "tool",
        "slug": "reference_management",
        "title": "Mendeley",
        "author": "Elsevier Reference Manager",
        "desc": "Desktop and web reference manager with built-in PDF annotation and citation plugin for Microsoft Word.",
        "features": "PDF library sync, citation plug-in, highlighting, collaborative groups",
        "url": "https://www.mendeley.com/",
        "tutorial_url": "https://www.mendeley.com/guides",
        "tags": "mendeley citation reference manager pdf word",
    },
    {
        "type": "tool",
        "slug": "reference_management",
        "title": "EndNote",
        "author": "Clarivate Reference Manager",
        "desc": "Full-featured commercial reference manager widely licensed by universities for large systematic reviews.",
        "features": "Cite While You Write, 7,000+ styles, deduplication, shared team libraries",
        "url": "https://endnote.com/",
        "tutorial_url": "https://clarivate.libguides.com/endnote_training",
        "tags": "endnote citation clarivate systematic review deduplication",
    },
    # ---------------- TOOLS: Statistical Analysis ----------------
    {
        "type": "tool",
        "slug": "statistical_analysis",
        "title": "Jamovi",
        "author": "Free Open-Source Statistics Software",
        "desc": "User-friendly graphical spreadsheet interface built on R — ideal free alternative to SPSS for students.",
        "features": "t-tests, ANOVA, regression, chi-square, live tables, R syntax export, add-on modules",
        "url": "https://www.jamovi.org/",
        "tutorial_url": "https://www.jamovi.org/community.html",
        "tags": "jamovi free spss alternative statistics r gui",
    },
    {
        "type": "tool",
        "slug": "statistical_analysis",
        "title": "R (with RStudio / Posit)",
        "author": "R Foundation / Posit",
        "desc": "Industry-standard free language for biostatistics, reproducible research, meta-analysis, and publication graphics.",
        "features": "tidyverse, ggplot2, survival, metafor, Quarto reproducible manuscripts",
        "url": "https://www.r-project.org/",
        "tutorial_url": "https://r4ds.hadley.nz/",
        "tags": "r rstudio statistics biostatistics coding meta-analysis",
    },
    {
        "type": "tool",
        "slug": "statistical_analysis",
        "title": "Python for Research",
        "author": "Python Software Foundation",
        "desc": "Versatile open-source language for data cleaning, statistical modeling, automation, and medical AI research.",
        "features": "pandas, SciPy, statsmodels, seaborn, Jupyter notebooks",
        "url": "https://www.python.org/",
        "tutorial_url": "https://jakevdp.github.io/PythonDataScienceHandbook/",
        "tags": "python pandas scipy statsmodels jupyter data analysis",
    },
    {
        "type": "tool",
        "slug": "statistical_analysis",
        "title": "IBM SPSS Statistics",
        "author": "IBM (Commercial / University License)",
        "desc": "Menu-driven statistical suite widely used in medical, nursing, and public health departments.",
        "features": "Descriptive tables, ANOVA, regression, survival, survey coding",
        "url": "https://www.ibm.com/products/spss-statistics",
        "tutorial_url": "https://www.youtube.com/playlist?list=PL4CC86349DEAEB64B",
        "tags": "spss ibm statistics health sciences",
    },
    {
        "type": "tool",
        "slug": "statistical_analysis",
        "title": "Stata",
        "author": "StataCorp (Commercial / University License)",
        "desc": "Preferred statistical package in epidemiology and global health for panel data, meta-analysis, and survey weighting.",
        "features": "Regression, survival, complex surveys, meta-analysis, reproducible do-files",
        "url": "https://www.stata.com/",
        "tutorial_url": "https://www.stata.com/links/resources-for-learning-stata/",
        "tags": "stata epidemiology survival meta-analysis statistics",
    },
    # ---------------- TOOLS: Literature Search ----------------
    {
        "type": "tool",
        "slug": "literature_search",
        "title": "PubMed",
        "author": "NCBI / National Library of Medicine",
        "desc": "Primary free search engine for 37M+ biomedical and life sciences citations and MeSH-indexed literature.",
        "features": "MeSH vocabulary, clinical queries, free full-text filter, direct PMC links",
        "url": "https://pubmed.ncbi.nlm.nih.gov/",
        "tutorial_url": "https://www.nlm.nih.gov/oet/ed/pubmed/",
        "tags": "pubmed literature search mesh biomedical",
    },
    {
        "type": "tool",
        "slug": "literature_search",
        "title": "Google Scholar",
        "author": "Google",
        "desc": "Fast multidisciplinary search for articles, theses, books, citation counts, and legal author-archived PDFs.",
        "features": "Citation alerts, 'Cited by' tracking, APA/Vancouver citation export",
        "url": "https://scholar.google.com/",
        "tags": "google scholar literature search citations",
    },
    {
        "type": "tool",
        "slug": "literature_search",
        "title": "Semantic Scholar",
        "author": "Allen Institute for AI",
        "desc": "Free AI-enhanced academic search highlighting key citations, paper summaries, and open-access PDFs.",
        "features": "TLDR summaries, influential citations filter, topic feeds, citation graphs",
        "url": "https://www.semanticscholar.org/",
        "tags": "semantic scholar ai literature search citations",
    },
    {
        "type": "tool",
        "slug": "literature_search",
        "title": "Connected Papers",
        "author": "Connected Papers",
        "desc": "Visual citation discovery tool that maps related prior and derivative research papers around one seed article.",
        "features": "Interactive similarity graph, prior works & derivative works lists",
        "url": "https://www.connectedpapers.com/",
        "tags": "connected papers graph literature discovery",
    },
    # ---------------- TOOLS: Systematic Review Tools ----------------
    {
        "type": "tool",
        "slug": "systematic_review_tools",
        "title": "Rayyan",
        "author": "Rayyan Systems",
        "desc": "Web and mobile app built to accelerate blinded title/abstract screening for systematic reviews.",
        "features": "Blinded dual screening, conflict resolution, inclusion/exclusion tags, deduplication",
        "url": "https://www.rayyan.ai/",
        "tags": "rayyan systematic review screening title abstract",
    },
    {
        "type": "tool",
        "slug": "systematic_review_tools",
        "title": "PRISMA Statement & Flow Diagrams",
        "author": "PRISMA Group",
        "desc": "Official reporting checklist and editable flow diagram templates for systematic reviews and meta-analyses.",
        "features": "PRISMA 2020 checklist, flow diagram templates, abstract checklist",
        "url": "https://www.prisma-statement.org/",
        "tags": "prisma systematic review meta-analysis checklist flow diagram",
    },
    {
        "type": "tool",
        "slug": "systematic_review_tools",
        "title": "RevMan (Review Manager)",
        "author": "Cochrane",
        "desc": "Official Cochrane web software for authoring systematic reviews, risk-of-bias tables, and forest plots.",
        "features": "Meta-analysis plots, RoB assessment, GRADE integration, collaborative authoring",
        "url": "https://revman.cochrane.org/",
        "tutorial_url": "https://www.youtube.com/@CochraneTraining",
        "tags": "revman cochrane meta-analysis forest plot systematic review",
    },
    # ---------------- TOOLS: Research Writing & Plagiarism ----------------
    {
        "type": "tool",
        "slug": "writing_plagiarism",
        "title": "Overleaf",
        "author": "Digital Science",
        "desc": "Collaborative cloud LaTeX editor with journal templates, BibTeX/Zotero sync, and automatic PDF compilation.",
        "features": "Real-time collaboration, journal templates, version history, clean math/tables",
        "url": "https://www.overleaf.com/",
        "tutorial_url": "https://www.overleaf.com/learn",
        "tags": "overleaf latex academic writing thesis template",
    },
    {
        "type": "tool",
        "slug": "writing_plagiarism",
        "title": "Grammarly",
        "author": "Grammarly",
        "desc": "Grammar, clarity, tone, and conciseness assistant widely used for polishing academic English manuscripts.",
        "features": "Grammar & punctuation checks, clarity suggestions, academic tone feedback",
        "url": "https://www.grammarly.com/",
        "tags": "grammarly writing grammar clarity plagiarism",
    },
    {
        "type": "tool",
        "slug": "writing_plagiarism",
        "title": "EQUATOR Network Reporting Guidelines",
        "author": "EQUATOR Network",
        "desc": "International hub hosting CONSORT, STROBE, PRISMA, CARE, and STARD reporting checklists for every study type.",
        "features": "Reporting checklists by design (RCT, observational, systematic review, case report)",
        "url": "https://www.equator-network.org/",
        "tags": "equator consort strobe prisma care stard writing reporting",
    },
    {
        "type": "tool",
        "slug": "writing_plagiarism",
        "title": "iThenticate (Institutional Plagiarism Check)",
        "author": "Turnitin / iThenticate",
        "desc": "Similarity-checking platform used by universities and major medical journals prior to peer review.",
        "features": "Similarity indexing against published journals, citation verification (usually via university)",
        "url": "https://www.ithenticate.com/",
        "tags": "plagiarism ithenticate turnitin integrity similarity",
    },
    # ---------------- TOOLS: Sample Size & Statistical Calculators ----------------
    {
        "type": "tool",
        "slug": "calculators",
        "title": "OpenEpi",
        "author": "Emory University / Open-Source",
        "desc": "Free web suite for sample size, power, odds ratios, relative risk, confidence intervals, and diagnostic tests.",
        "features": "Sample size (cross-sectional, cohort, case-control, RCT), OR/RR, 2×2 tables, CI, p-values",
        "url": "https://www.openepi.com/",
        "tags": "openepi sample size odds ratio relative risk confidence interval calculator",
    },
    {
        "type": "tool",
        "slug": "calculators",
        "title": "G*Power",
        "author": "Heinrich Heine University Düsseldorf",
        "desc": "Free desktop statistical power and sample size calculator widely accepted in thesis proposals and ethics reviews.",
        "features": "t-tests, F-tests/ANOVA, chi-square, z-tests, exact tests, power curves",
        "url": "https://www.psychologie.hhu.de/arbeitsgruppen/allgemeine-psychologie-und-arbeitspsychologie/gpower",
        "tags": "gpower sample size power calculation t-test anova chi-square",
    },
    {
        "type": "tool",
        "slug": "calculators",
        "title": "MedCalc Free Online Calculators",
        "author": "MedCalc Software",
        "desc": "Free browser calculators for odds ratio, relative risk, sensitivity/specificity, NNT, and confidence intervals.",
        "features": "Diagnostic test evaluation, OR, RR, comparison of proportions/means, statistical significance",
        "url": "https://www.medcalc.org/calc/",
        "tags": "medcalc odds ratio relative risk diagnostic sensitivity specificity calculator",
    },
    {
        "type": "tool",
        "slug": "calculators",
        "title": "Raosoft Sample Size Calculator",
        "author": "Raosoft",
        "desc": "Fast online sample size calculator tailored for descriptive surveys and finite population sampling.",
        "features": "Population size, margin of error, confidence level, response distribution",
        "url": "https://www.raosoft.com/samplesize.html",
        "tags": "raosoft survey sample size margin of error confidence level",
    },
]

DAILY_LESSONS = [
    (
        "Research Methodology",
        "Framing Clinical Questions with PICO",
        "Before searching PubMed, structure your question using PICO: Population (who?), Intervention/Exposure (what?), Comparison (versus what?), and Outcome (measured how?).",
        "A sharp PICO question cuts irrelevant search hits and directly informs your study design.",
    ),
    (
        "Biostatistics",
        "P-Value vs. Confidence Interval",
        "A p-value only tells you how compatible your data are with the null hypothesis — not how large or clinically important an effect is. Always report a 95% confidence interval alongside it.",
        "If an effect is statistically significant (p < 0.05) but the CI includes trivial values, question its clinical relevance.",
    ),
    (
        "Epidemiology",
        "Incidence vs. Prevalence",
        "Incidence measures NEW cases arising in a population at risk over time (measures risk). Prevalence measures ALL existing cases at a point or period in time (measures burden).",
        "A treatment that prolongs survival without curing a disease increases prevalence even if incidence stays constant.",
    ),
    (
        "Epidemiology",
        "Odds Ratio (OR) vs. Relative Risk (RR)",
        "Use RR in cohort studies and RCTs where incidence is directly observed. Use OR in case-control studies. When the outcome is rare (<10%), OR approximates RR; when common, OR exaggerates the association.",
        "Never interpret an odds ratio of 3.0 for a common outcome as 'three times the risk'.",
    ),
    (
        "Research Methodology",
        "Choosing the Right Study Design",
        "Cross-sectional studies capture prevalence at one snapshot. Case-control studies start with outcome and suit rare diseases. Cohort studies start with exposure. RCTs minimize confounding via randomization.",
        "Observational designs show association; only well-conducted RCTs (or rigorous causal methods) strongly support causation.",
    ),
    (
        "Biostatistics",
        "Type I (α) and Type II (β) Errors",
        "Type I error (α, typically 0.05) is a false positive — rejecting a true null hypothesis. Type II error (β, typically 0.20) is a false negative — missing a real effect. Statistical power equals 1 − β (usually ≥80%).",
        "Low sample size reduces power and makes real clinical effects easy to miss.",
    ),
    (
        "Epidemiology",
        "Sensitivity vs. Specificity (SnNOut & SpPIn)",
        "Sensitivity is the probability a test is positive when disease is present (rule OUT when negative: SnNOut). Specificity is the probability a test is negative when disease is absent (rule IN when positive: SpPIn).",
        "Predictive values (PPV, NPV) depend heavily on disease prevalence — sensitivity and specificity do not.",
    ),
    (
        "Data Analysis",
        "Clean Data Before You Test",
        "Before running any hypothesis test, check missing values, duplicates, impossible outliers (e.g., age = 250), inconsistent units, and categorical coding errors.",
        "Always preserve the raw dataset untouched and perform cleaning in a documented, reproducible script.",
    ),
    (
        "Biostatistics",
        "Mean ± SD vs. Median (IQR)",
        "Report Mean and Standard Deviation (SD) for symmetric, approximately normal data. Report Median and Interquartile Range (IQR) for skewed data or data with outliers.",
        "Look at histograms and boxplots before choosing parametric vs. non-parametric tests.",
    ),
    (
        "Research Methodology",
        "Avoiding Selection Bias and Confounding",
        "Selection bias occurs when recruited participants systematically differ from the target population. Confounding occurs when a third variable is linked to both exposure and outcome (not on the causal pathway).",
        "Address confounding by design (randomization, restriction, matching) or analysis (multivariable regression).",
    ),
    (
        "Data Analysis",
        "Tables vs. Figures in Manuscripts",
        "Use tables when readers need exact numerical values (e.g., baseline demographics, adjusted ORs with 95% CIs). Use figures to show distributions, trends over time, or comparisons across groups.",
        "Every table and figure should be self-explanatory with a clear title, units, and sample size (n).",
    ),
    (
        "Research Methodology",
        "Reporting Guidelines Save Revisions",
        "Match your manuscript to its EQUATOR checklist before submission: CONSORT for RCTs, STROBE for observational studies, PRISMA for systematic reviews, and CARE for case reports.",
        "Following the right reporting guideline prevents missing methods details that trigger desk rejections.",
    ),
]


def seed_database(db: Database) -> dict[str, int]:
    """Seed categories, legally accessible resources, and daily lessons idempotently."""
    cat_ids: dict[tuple[str, str], int] = {}
    for rtype, slug, name, desc, topic_guide, order in CATEGORIES:
        cid = db.ensure_category(
            rtype,
            slug,
            name,
            description=desc,
            topic_guide=topic_guide,
            sort_order=order,
        )
        cat_ids[(rtype, slug)] = cid

    added_resources = 0
    for item in RESOURCES:
        cid = cat_ids[(item["type"], item["slug"])]
        if db.resource_exists(item["type"], cid, item["title"]):
            continue
        db.add_resource(
            resource_type=item["type"],
            category_id=cid,
            title=item["title"],
            author_or_source=item.get("author", ""),
            year=item.get("year", ""),
            description=item.get("desc", ""),
            features=item.get("features", ""),
            url=item.get("url", ""),
            tutorial_url=item.get("tutorial_url", ""),
            tags=item.get("tags", ""),
        )
        added_resources += 1

    for category, title, content, takeaway in DAILY_LESSONS:
        db.upsert_daily_lesson(category, title, content, takeaway)

    return {"categories": len(cat_ids), "resources_added": added_resources, "lessons": len(DAILY_LESSONS)}
