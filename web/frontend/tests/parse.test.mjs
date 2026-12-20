// Tests for the gene-list readers in src/api.js.  Run:  npm test   (Node's built-in test runner)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseGenes, parseUpload } from "../src/api.js";

const EX = new URL("../../examples/", import.meta.url);

test("pasted lists: commas, spaces, new lines, lower case, duplicates", () => {
  assert.deepEqual(parseGenes("snca, LRRK2\nPRKN  pink1;SNCA"), ["SNCA", "LRRK2", "PRKN", "PINK1"]);
});

test("pasted lists drop header words and non-gene text", () => {
  assert.deepEqual(parseGenes("gene\nMYH7\n!!!\nTNNT2"), ["MYH7", "TNNT2"]);
});

test("GWAS Catalog export: uses MAPPED_GENE and splits 'A - B' and 'A, B'", () => {
  const tsv = "DATE ADDED TO CATALOG\tPUBMEDID\tMAPPED_GENE\tP-VALUE\n" +
    "2018-10-10\t30054594\tTMCO1\t6E-92\n2019-05-01\t31060002\tLINC00970 - ATP1B1\t2E-30\n" +
    "2020-01-01\t3\tCDKN2B-AS1, CDKN2A\t1E-20\n2020-01-02\t4\tNR\t1E-12\n";
  const r = parseUpload(tsv, "gwas.tsv");
  assert.equal(r.column, "MAPPED_GENE");
  assert.deepEqual(r.genes, ["TMCO1", "LINC00970", "ATP1B1", "CDKN2B-AS1", "CDKN2A"]);
});

test("GWAS Catalog website table: 'Mapped gene' header", () => {
  const csv = "Variant and risk allele,P-value,Mapped gene,Reported trait\nrs148755083-C,1e-18,IL36RN,psoriasis\n" +
    "rs17716942-T,5e-13,KCNH7,psoriasis\nrs2066819-C,4e-15,STAT2,psoriasis\nHLA-C*06:02-?,8e-12,-,psoriasis\n";
  const r = parseUpload(csv, "export.csv");
  assert.equal(r.column, "Mapped gene");
  assert.deepEqual(r.genes, ["IL36RN", "KCNH7", "STAT2"]);
});

test("Open Targets export: 'symbol' column, quoted commas in other columns", () => {
  const csv = 'symbol,targetName,globalScore\nMYOC,myocilin,0.85\nCYP1B1,"cytochrome P450, 1B1",0.66\nOPTN,optineurin,0.7\n';
  const r = parseUpload(csv, "ot.csv");
  assert.equal(r.column, "symbol");
  assert.deepEqual(r.genes, ["MYOC", "CYP1B1", "OPTN"]);
});

test("GEO2R table: 'Gene.symbol', quoted cells, 'A///B' and empty cells", () => {
  const tsv = '"ID"\t"adj.P.Val"\t"Gene.symbol"\n"200001_at"\t1e-5\t"CAPNS1"\n"200002_at"\t1e-5\t"RPL35///RPL35P1"\n' +
    '"200003_at"\t1e-4\t""\n"200004_at"\t1e-4\t"EIF4G2"\n';
  const r = parseUpload(tsv, "geo2r.tsv");
  assert.equal(r.column, "Gene.symbol");
  assert.deepEqual(r.genes, ["CAPNS1", "RPL35", "RPL35P1", "EIF4G2"]);
});

test("no telling header: picks the most gene-like column", () => {
  const csv = "id,value,name\n1,0.5,BRCA1\n2,0.7,BRCA2\n3,0.1,PALB2\n";
  const r = parseUpload(csv, "x.csv");
  assert.equal(r.column, "name");
  assert.deepEqual(r.genes, ["BRCA1", "BRCA2", "PALB2"]);
});

test("plain one-gene-per-line text file", () => {
  const r = parseUpload(readFileSync(new URL("hypertrophic_cardiomyopathy.txt", EX), "utf8"), "hcm.txt");
  assert.equal(r.column, null);
  assert.equal(r.genes.length, 16);
});

test("every example dataset reads the 'gene' column completely", () => {
  for (const [f, n] of [["psoriasis_GWAS_Catalog.csv", 120], ["bipolar_disorder_GWAS_Catalog.csv", 120],
    ["glaucoma_GWAS_before_2019.csv", 33], ["alzheimer_brain_DEGs_GSE5281.csv", 80], ["primary_ciliary_dyskinesia.csv", 16]]) {
    const r = parseUpload(readFileSync(new URL(f, EX), "utf8"), f);
    assert.equal(r.column, "gene", f);
    assert.equal(r.genes.length, n, f);
  }
});
