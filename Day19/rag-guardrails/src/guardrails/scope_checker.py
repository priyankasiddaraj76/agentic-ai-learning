import re

ALLOWED_TOPICS = [
    # Computational biology and bioinformatics
    "computational biology",
    "bioinformatics",
    "computational genomics",
    "genomics",
    "proteomics",
    "transcriptomics",
    "metabolomics",
    "systems biology",

    # Genetics and molecular biology
    "genetics",
    "genome",
    "genome sequencing",
    "gene expression",
    "gene regulation",
    "genetic variation",
    "mutation",
    "dna",
    "rna",
    "protein",
    "molecular biology",

    # Sequencing and NGS
    "next generation sequencing",
    "ngs",
    "whole genome sequencing",
    "whole exome sequencing",
    "rna sequencing",
    "rna-seq",
    "single cell sequencing",
    "sequencing data",
    "sequence alignment",
    "read mapping",

    # Bioinformatics algorithms and tools
    "sequence alignment",
    "multiple sequence alignment",
    "blast",
    "biopython",
    "phylogenetics",
    "phylogenetic tree",
    "genome assembly",
    "variant calling",
    "annotation",
    "gene annotation",
    "protein structure prediction",

    # Biological databases and data analysis
    "genbank",
    "ncbi",
    "ensembl",
    "uniprot",
    "pdb",
    "biological databases",
    "biological data analysis",
    "genomic data",
    "biological sequence",
    "gene ontology",

    # Machine learning and computational methods
    "machine learning in biology",
    "deep learning in biology",
    "biological data modeling",
    "statistical genetics",
    "population genetics",
    "differential gene expression",
    "pathway analysis",
    "functional enrichment analysis",

    # Research applications
    "cancer genomics",
    "personalized medicine",
    "precision medicine",
    "drug discovery",
    "drug response prediction",
    "disease genetics",
    "evolutionary biology",
    "structural bioinformatics",
    "biological networks",
    "protein interactions",
]

def is_in_scope(question: str) -> bool:
    normalised = question.lower()
    return any(
        re.search(
            rf"\b{re.escape(topic)}\b",
            normalised,
        )
        for topic in ALLOWED_TOPICS
    )