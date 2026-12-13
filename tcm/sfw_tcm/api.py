"""SFW-TCM FastAPI 服务化 (T5)"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import json, time, hashlib, hmac

try:
    from fastapi import FastAPI, WebSocket
    from pydantic import BaseModel
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

from sfw_tcm import diagnose, CaseStore, SYNDROME_DIMS


class DiagnoseRequest:
    """辨证请求"""
    def __init__(self, symptoms: Dict[str, int], age: int = 40,
                 gender: str = "男", pregnancy: bool = False,
                 western_drugs: Optional[List[str]] = None):
        self.symptoms = symptoms
        self.age = age
        self.gender = gender
        self.pregnancy = pregnancy
        self.western_drugs = western_drugs or []


def build_app(case_store: CaseStore = None):
    if not HAS_FASTAPI:
        return None

    app = FastAPI(title="SFW-TCM 中医认知引擎", version="1.0.0")
    store = case_store or CaseStore("tcm_cases.db")

    @app.post("/cognitive/diagnose")
    async def diagnose_endpoint(req: dict):
        patient = {
            "symptoms": req.get("symptoms", {}),
            "age": req.get("age", 40),
            "gender": req.get("gender", "男"),
            "pregnancy": req.get("pregnancy", False),
            "western_drugs": req.get("western_drugs", []),
        }
        result = diagnose(patient)
        # 病案落库 (异步可优化)
        try:
            store.save(patient, result)
        except Exception:
            pass
        return {
            "syndrome": result["syndrome_vector"],
            "candidate_herbs": result["candidate_herbs"][:6],
            "recommended_formula": result["formula"][:3],
            "roles": result["roles"],
            "incompatibility": result["incompatibility"],
            "herb_drug_interaction": result["herb_drug_interaction"],
            "safety_warnings": result["safety_warnings"],
            "must_review": True,
            "disclaimer": result["disclaimer"],
            "timestamp": time.time(),
        }

    @app.get("/cognitive/herb/{name}")
    async def herb_detail(name: str):
        from sfw_tcm import HERBS
        for h in HERBS:
            if h["name"] == name:
                return h
        return {"error": "not_found"}

    @app.get("/metrics")
    async def metrics():
        """Prometheus 风格指标"""
        return {
            "tcm_cases_total": len(store.replay(limit=100000)),
            "tcm_herbs_total": 50,
            "tcm_formulas_total": 12,
            "tcm_incompatibility_rules": 16 + 9,
            "health": "ok",
        }

    @app.websocket("/cognitive/stream")
    async def stream(websocket: WebSocket):
        await websocket.accept()
        # 实时证候流 (简化)
        import asyncio
        while True:
            await websocket.send_json({"heartbeat": time.time()})
            await asyncio.sleep(1.0)

    return app


# 纯标准库等价 (无需 fastapi 也能跑)
class CognitiveTCMService:
    def __init__(self):
        self.store = CaseStore(":memory:")
        self.secret = "tcm_hmac_secret"

    def diagnose(self, symptoms: Dict[str, int], **kw) -> Dict:
        patient = {"symptoms": symptoms, "age": kw.get("age",40),
                   "gender": kw.get("gender","男"),
                   "pregnancy": kw.get("pregnancy", False),
                   "western_drugs": kw.get("western_drugs", [])}
        result = diagnose(patient)
        self.store.save(patient, result)
        return result

    def sign(self, payload: str) -> str:
        return hmac.new(self.secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
