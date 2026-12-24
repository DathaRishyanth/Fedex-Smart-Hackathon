"""Model-directed investigation. Control flow is bounded, evidence policy is not negotiable."""
import json
import re

from agent.budget import BudgetExceeded
from agent.connectors.base import Refused
from agent.hypotheses.engine import hypothesis
from agent.masking import mask_data
from agent.planner.evidence import Evidence
from agent.planner.protocol import InvalidAction, PROMPT, TOOLS, VERSION, canonical, check_call, digest
from agent.planner.verify import assess, challenge, choose
from agent.reader.injection import sanitize


def insufficient(reason):
    return {"confirmed": None, "confidence": 0.0, "basis": "No verified trigger established",
            "missing": [reason]}


class Investigation:
    def __init__(self, ctx):
        self.ctx = ctx
        self.cfg = ctx["cfg"]
        self.trace = ctx["trace"]
        self.model = ctx["llm"]
        self.budget = ctx["budget"]
        self.ev = Evidence(ctx)
        self.cases = {}
        self.queries = set()
        self.tries = 0
        self.errors = 0
        self.feedback = "Choose the most informative first read."
        self.domain = ctx["playbook"]["class"]
        self.proximate = None
        self.initial_tokens = sum(self.model.tokens.values())

    def state(self):
        playbook = self.ctx["playbook"]
        state = {"turns_left": self.cfg["max_model_calls"] - self.tries,
                 "available_sources": self.ev.sources, "nodes": self.ev.topology(),
                 "onset": self.ctx["onset"], "detected_at": self.ctx["manifest"]["detected_at"],
                 "classes": sorted(self.ctx["playbooks"]),
                 "hint": {"domain": playbook["class"], "sources": playbook["evidence_checklist"],
                          "possibilities": playbook["typical_hypotheses"]},
                 "hypotheses": [c.summary() for c in self.cases.values()],
                 "reads": self.ev.reads, "feedback": self.feedback, "untrusted_rows": []}
        # Rebuild from the ledger, never concatenate untrusted text into the system prompt.
        # Prefer the latest result, detector seed, then recent context up to the byte cap.
        newest = [lid for read in reversed(self.ev.reads) for lid in read["ids"]]
        ids = list(dict.fromkeys(newest[:5] + self.ev.seed + newest[5:]))
        for lid in ids:
            state["untrusted_rows"].append(self.ev.visible[lid])
            if len(canonical(state)) > self.cfg["max_state_bytes"]:
                state["untrusted_rows"].pop()
                break
        if len(canonical(state)) > self.cfg["max_state_bytes"]:
            raise BudgetExceeded("context limit reached")
        return state

    def step(self, name, a, displayed):
        pending = next((c for c in self.cases.values() if c.h["status"] == "open"), None)
        if pending and name not in ("assess", "abstain"):
            raise InvalidAction("assess the pending probe first")
        if name == "inspect":
            key = (a["source"], a["node"], a["window"], a["page"])
            if key in self.queries:
                raise InvalidAction("identical read, try a different source, window or page")
            self.ev.read(a)
            self.queries.add(key)
            self.feedback = "Read complete. Use the latest rows to revise or test a hypothesis."
        elif name == "challenge":
            if not self.queries:
                raise InvalidAction("inspect a relevant source before a challenge")
            if len(self.cases) >= self.cfg["max_candidates"]:
                raise BudgetExceeded("hypothesis cap reached")
            if any(c.trigger == a["trigger"]["id"] and
                   (c.rejected or c.args["probe"] == a["probe"]) for c in self.cases.values()):
                raise InvalidAction("rejected trigger or duplicate challenge")
            case = challenge(self.ev, a, displayed, len(self.cases) + 1)
            self.cases[case.h["id"]] = case
            self.feedback = "Assess the pending probe. " + case.reason
            self.trace.add("hypothesis_opened", **case.summary())
        elif name == "assess":
            if not pending or a["id"] != pending.h["id"]:
                raise InvalidAction("unknown pending hypothesis")
            assess(self.ev, pending, a, displayed)
            self.trace.add("hypothesis_assessed", score=pending.score, **pending.summary())
            self.feedback = pending.h["status"] + ". " + pending.reason
        elif name == "finish":
            if a["domain"] not in self.ctx["playbooks"] or a["id"] not in self.cases:
                raise InvalidAction("unknown hypothesis or class")
            selected = self.cases[a["id"]]
            result = choose(self.ev, self.cases.values(), selected)
            self.domain = a["domain"]
            result["interpretation"] = {"hypothesis": selected.h["claim"], "assessment": selected.interpretation,
                                        "ledger_ids": selected.h["supporting_ledger_ids"]}
            return result
        elif name == "proximate":
            proof = a["symptom"]
            r = self.ev.proof(proof, displayed)
            if not self.queries or proof["id"] not in self.ev.symptoms or r.source not in ("logs", "orchestrator"):
                raise InvalidAction("inspect first, then cite a direct error or failed task")
            detail = r.data.get("message") if r.source == "logs" else r.data.get("detail")
            if not detail or proof["quote"] not in detail or len(proof["quote"]) < 4:
                raise InvalidAction("cite a specific observed failure detail")
            claim = f"Proximate cause only: {self.ev.first} reported “{proof['quote']}”. Trigger unknown."
            h = hypothesis(len(self.cases) + 1, claim, [proof["id"]], self.ev.reads[-1], "An independently linked trigger is found")
            h["status"] = "supported"
            self.proximate = h
            return {"confirmed": {"h": h, "candidate": None, "proximate": True},
                    "confidence": .35, "basis": "Direct error only. No causal attribution.",
                    "missing": [a["missing"]]}
        elif name == "abstain":
            return insufficient(a["missing"])

    def ask(self, state):
        remaining = self.cfg["max_model_tokens"] - (sum(self.model.tokens.values()) - self.initial_tokens)
        reserve = len(canonical([PROMPT, TOOLS, state])) + 512
        allowance = min(self.cfg["max_output_tokens"], remaining - reserve)
        if allowance <= 0:
            raise BudgetExceeded("model token budget exhausted")
        self.budget.step()
        self.tries += 1
        self.model._used(self.model.model)
        timeout = min(self.cfg["model_timeout_s"], self.budget.max_seconds - self.budget.elapsed)
        if timeout <= 0:
            raise BudgetExceeded("deadline reached")
        try:
            reply = self.model.decide(state, timeout, allowance)
        except InvalidAction:
            raise InvalidAction("invalid model response format") from None
        except (json.JSONDecodeError, UnicodeError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            raise InvalidAction("malformed model response") from None
        except Exception as exc:
            # Never log provider exception strings, which may contain sensitive payloads.
            self.trace.add("planner_error", error=type(exc).__name__)
            raise BudgetExceeded("planner unavailable or replay mismatch") from None
        if self.budget.elapsed >= self.budget.max_seconds:
            raise BudgetExceeded("deadline reached")
        if sum(self.model.tokens.values()) - self.initial_tokens > self.cfg["max_model_tokens"]:
            raise BudgetExceeded("model token budget exhausted")
        name, args = check_call(reply)
        clean, hit = sanitize(mask_data(args))
        if hit or clean != args:
            raise InvalidAction("unsafe or sensitive content in action")
        # Never promote invented record IDs, explicit URLs or new quantitative claims.
        # This check is additional to exact scalar proof checks, not semantic entailment.
        for field in ("hypothesis", "interpretation", "missing", "question", "falsifier"):
            text = args.get(field, "")
            if re.search(r"(?i)https?://|\bL[0-9]{4,}\b", text):
                raise InvalidAction("use structured evidence references only")
            if field in ("hypothesis", "interpretation"):
                known = canonical(state["untrusted_rows"])
                if any(n not in known for n in re.findall(r"\b[0-9]{2,}(?:\.[0-9]+)?\b", text)):
                    raise InvalidAction("unobserved numeric claim")
        return name, args

    def run(self):
        result, stopped = None, None
        try:
            while self.tries < self.cfg["max_model_calls"]:
                state = self.state()
                state_hash = digest(state)
                displayed = {r["id"] for r in state["untrusted_rows"]}
                try:
                    name, args = self.ask(state)
                    result = self.step(name, args, displayed)
                    self.trace.add("planner_call", turn=self.tries, state_hash=state_hash, protocol=VERSION,
                                   visible_ids=sorted(displayed), call={"name": name, "arguments": args})
                    if self.budget.elapsed >= self.budget.max_seconds:
                        raise BudgetExceeded("deadline reached")
                    if result is not None:
                        break
                    self.trace.add("loop", reason=self.feedback)
                except InvalidAction as exc:
                    self.errors += 1
                    self.feedback = str(exc)
                    self.ctx["connector"].audit.log("planner_denied", self.feedback, allowed=False)
                    self.trace.add("planner_denied", turn=self.tries, reason=self.feedback)
                    if self.errors >= self.cfg["max_action_errors"]:
                        raise BudgetExceeded("invalid action cap reached") from None
            if result is None:
                raise BudgetExceeded("model turn cap reached")
        except (BudgetExceeded, Refused, OSError) as exc:
            stopped = str(exc) if isinstance(exc, BudgetExceeded) else "evidence read unavailable"
            result = insufficient("Complete the interrupted investigation with verified observations")
        for case in self.cases.values():
            if case.h["status"] == "open":
                case.h["status"] = "inconclusive"
                self.trace.add("hypothesis_closed", id=case.h["id"], status="inconclusive", reason="unassessed probe")
        self.trace.add("stop", reason=stopped or ("diagnosis" if result["confirmed"] else "abstained"),
                       calls=self.tries, denied=self.errors, domain=self.domain)
        result["domain"] = self.domain
        hypotheses = [c.h for c in self.cases.values()]
        return result, hypotheses + ([self.proximate] if self.proximate and not stopped else []), stopped
