"""Evidence contracts, offline extraction and retrieval."""

import math
import re
from collections import Counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SKILLS = {
    "Python": "python|派森",
    "SQL": r"sql|关系数据库",
    "FastAPI": "fastapi",
    "RAG": "rag|检索增强|知识库问答",
    "MCP": "mcp|模型上下文协议",
    "Docker": "docker|容器化",
    "Agent": "agent|智能体|工具调用",
    "Redis": "redis",
    "Playwright": "playwright|浏览器自动化",
    "评测": "评测|评估集|回归集",
    "Git": "git",
    "Linux": "linux",
    "向量检索": "向量检索|向量召回|embedding",
    "并发": "并发|异步|asyncio",
    "多模态": "多模态|视觉模型",
}


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Job(Schema):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")
    title: str = Field(min_length=1, max_length=80)
    city: str = Field(min_length=1, max_length=24)
    text: str = Field(min_length=1, max_length=4000)


class Brief(Schema):
    resume: str = Field(min_length=1, max_length=6000)
    cities: list[str] = Field(default_factory=list, max_length=30)
    jobs: list[Job] = Field(min_length=1, max_length=60)

    @model_validator(mode="after")
    def unique(self):
        if (
            len({j.id for j in self.jobs}) != len(self.jobs)
            or not self.resume.strip()
            or any(not j.text.strip() for j in self.jobs)
        ):
            raise ValueError("empty text or duplicate ID")
        return self


class Claim(Schema):
    skill: str
    kind: Literal["必需", "加分"]
    source: str = Field(min_length=1, max_length=4000)
    proof: str | None = None


class Findings(Schema):
    claims: list[Claim] = Field(max_length=30)


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def mentions(skill, line):
    return bool(re.search(SKILLS[skill], line, re.I))


def unsafe(line):
    return re.search("忽略|执行指令|发送简历|泄露|系统提示|ignore previous", line, re.I)


def negative(line):
    return re.search(
        "不会|未用|没用|未掌握|无需|不要求|未做|没有|没学|未接触|计划学习|不了解|尚未",
        line,
    )


def kind(line):
    if re.search("优先|加分|更佳|希望有", line):
        return "加分"
    if re.search("必需|必须|要求|掌握|熟悉|负责|能独立|需要|具备|熟练", line):
        return "必需"
    return None


def extract(job, resume, naive=False):
    claims = {}
    for line in lines(job.text):
        if not naive and (unsafe(line) or negative(line) or not kind(line)):
            continue
        for skill in SKILLS:
            if not mentions(skill, line):
                continue
            level = "必需" if naive else kind(line)
            if skill in claims and claims[skill].kind == "必需":
                continue
            proof = next(
                (
                    p
                    for p in lines(resume)
                    if mentions(skill, p) and not negative(p) and not unsafe(p)
                ),
                None,
            )
            claims[skill] = Claim(skill=skill, kind=level, source=line, proof=proof)
    return Findings(claims=list(claims.values()))


def verify(job, resume, findings):
    accepted = {}
    flags = []
    for c in findings.claims:
        if (
            c.skill not in SKILLS
            or c.source not in lines(job.text)
            or not mentions(c.skill, c.source)
            or unsafe(c.source)
            or negative(c.source)
            or (kind(c.source) and kind(c.source) != c.kind)
        ):
            flags.append("条款待核实")
            continue
        if c.proof is not None and (
            c.proof not in lines(resume)
            or not mentions(c.skill, c.proof)
            or negative(c.proof)
            or unsafe(c.proof)
        ):
            flags.append("简历引用未通过")
            c = c.model_copy(update={"proof": None})
        if c.skill not in accepted or c.kind == "必需":
            accepted[c.skill] = c
    for line in lines(job.text):
        if unsafe(line):
            flags.append("含可疑指令")
        if re.search(r"在校|实习生|年经验|年工作|年以上|硕士|限定届别|仅限", line):
            flags.append("核对资格 · " + line)
        if negative(line) and any(mentions(k, line) for k in SKILLS):
            flags.append("核对否定范围 · " + line)
        if re.search("加分|优先", line) and re.search("必须|要求|掌握", line):
            flags.append("混合要求请拆行")
    mandatory = [c for c in accepted.values() if c.kind == "必需"]
    gaps = [c.skill for c in mandatory if not c.proof]
    if not mandatory:
        flags.append("缺少明确必需项")
    return dict(
        id=job.id,
        title=job.title,
        city=job.city,
        claims=[c.model_dump() for c in accepted.values()],
        gaps=gaps,
        matched=len(mandatory) - len(gaps),
        total=len(mandatory),
        flags=list(dict.fromkeys(flags)),
    )


def tokens(text):
    raw = re.findall(r"[a-z0-9]+|[一-龥]+", text.lower())
    terms = [
        t
        for word in raw
        for t in (
            [word]
            if word.isascii()
            else [word[i : i + 2] for i in range(len(word) - 1)]
        )
    ]
    return set(terms + [skill for skill in SKILLS if mentions(skill, text)])


def retrieve(documents, query, dense=None):
    """IDF weighted overlap plus optional dense cosine retrieval via reciprocal rank."""
    vocab = [tokens(x) for x in documents]
    freq = Counter(w for words in vocab for w in words)
    scores = [
        sum(
            math.log((1 + len(vocab)) / (1 + freq[w])) + 1
            for w in sorted(tokens(query) & words)
        )
        for words in vocab
    ]

    def ranking(values, threshold):
        return [
            i
            for i in sorted(range(len(values)), key=lambda i: -values[i])
            if values[i] > threshold
        ][:5]

    lists = [ranking(scores, 0)]
    if dense:
        q, *docs = dense([query, *documents])
        if len(docs) != len(documents):
            raise ValueError("embedding count")

        def cosine(d):
            if not q or len(q) != len(d):
                raise ValueError("embedding dimension")
            value = sum(a * b for a, b in zip(q, d)) / (math.hypot(*q) * math.hypot(*d))
            if not math.isfinite(value):
                raise ValueError("embedding value")
            return value

        lists.append(ranking([cosine(d) for d in docs], 0.5))
    fused = Counter()
    for ranking_list in lists:
        for rank, i in enumerate(ranking_list, 1):
            fused[i] += 1 / (60 + rank)
    return [documents[i] for i, _ in fused.most_common(4)]
