"""FastAPI cloud-native inference server with Auth, CRUD, SQLite persistence, and Prometheus metrics."""

from __future__ import annotations

import logging
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from auth import create_access_token, decode_access_token, hash_password, verify_password
from dashboard import DASHBOARD_HTML
from database import (
    create_rule,
    create_user,
    delete_rule,
    delete_scan,
    get_matching_rule,
    get_user_by_username,
    init_db,
    list_rules,
    list_scans,
    record_scan,
    update_rule,
)
from heuristic_detector import heuristic_predict
from url_feature_extractor import analyze_url_signals, extract_features_vector, normalize_url

try:
    from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
except ImportError:  # pragma: no cover
    CONTENT_TYPE_LATEST = "text/plain"
    Counter = Histogram = generate_latest = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("url_guard_backend")

BASE_DIR = Path(__file__).resolve().parent
MODEL_CANDIDATES = [BASE_DIR / "model.joblib", BASE_DIR / "model.pkl"]

init_db()

if Counter is not None and Histogram is not None:
    PREDICTION_COUNTER = Counter(
        "url_guard_predictions_total",
        "Total URL predictions served",
        ["verdict", "mode"],
    )
    PREDICTION_LATENCY = Histogram(
        "url_guard_prediction_latency_seconds",
        "Latency of /predict endpoint in seconds",
    )
else:
    PREDICTION_COUNTER = None
    PREDICTION_LATENCY = None


class PredictRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    source: str = Field(default="api", max_length=32)


class PredictResponse(BaseModel):
    url: str
    prediction: str
    confidence: float
    risk_factors: List[str]
    tip: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_path: Optional[str]
    mode: str


class AuthRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class RuleCreate(BaseModel):
    pattern: str = Field(..., min_length=2, max_length=255)
    action: str = Field(..., pattern="^(allow|block)$")
    reason: str = Field(..., min_length=2, max_length=255)


class RuleUpdate(BaseModel):
    action: str = Field(..., pattern="^(allow|block)$")
    reason: str = Field(..., min_length=2, max_length=255)


CURATED_TIPS = {
    "malicious_https": "Never enter passwords or payment details on unencrypted HTTP pages—look for HTTPS and verify the exact domain spelling.",
    "malicious_ip": "Legitimate services rarely host login pages on raw IP addresses. Close the tab and navigate via an official bookmark.",
    "malicious_punycode": "Attackers register lookalike domains using international characters (Punycode). Always double-check the address bar before signing in.",
    "malicious_keyword": "Urgent 'verify' or 'account suspended' links are classic phishing lures. Open a new tab and log in through the official site instead.",
    "malicious_shortener": "Shortened URLs hide the real destination. Preview shortened links or avoid clicking them from unexpected messages.",
    "malicious_general": "When a link looks suspicious, do not download files or enter credentials. Verify the sender through a trusted channel first.",
    "safe_general": "Even on safe sites, use a password manager and enable phishing-resistant 2FA (authenticator app or security key) on important accounts.",
}


def _select_tip(prediction: str, risk_factors: List[str]) -> str:
    if prediction != "malicious":
        return CURATED_TIPS["safe_general"]
    joined = " ".join(risk_factors).lower()
    if "ip address" in joined:
        return CURATED_TIPS["malicious_ip"]
    if "punycode" in joined:
        return CURATED_TIPS["malicious_punycode"]
    if "http instead of https" in joined:
        return CURATED_TIPS["malicious_https"]
    if "shortener" in joined:
        return CURATED_TIPS["malicious_shortener"]
    if "keyword" in joined:
        return CURATED_TIPS["malicious_keyword"]
    return CURATED_TIPS["malicious_general"]


def _load_model() -> Tuple[Optional[Any], Optional[str]]:
    for candidate in MODEL_CANDIDATES:
        if not candidate.exists():
            continue
        try:
            try:
                import joblib  # type: ignore

                model = joblib.load(candidate)
                logger.info("Loaded ML model from %s using joblib.", candidate.name)
                return model, candidate.name
            except ImportError:
                import pickle

                with candidate.open("rb") as f:
                    model = pickle.load(f)
                logger.info("Loaded ML model from %s using pickle.", candidate.name)
                return model, candidate.name
        except Exception as exc:
            logger.warning("Failed to load model from %s: %s", candidate.name, exc)
    logger.info("No pre-trained model file found; using heuristic fallback detector.")
    return None, None


ML_MODEL, LOADED_MODEL_NAME = _load_model()

app = FastAPI(
    title="URL Guard Cloud-Native API",
    description="DevOps-ready FastAPI backend for real-time malicious URL detection, auth, CRUD rules, and Prometheus metrics.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_origin_regex=r"^chrome-extension://.*$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)


def get_optional_user(authorization: Optional[str] = Header(default=None)) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    return decode_access_token(token)


def require_user(user: Optional[Dict[str, Any]] = Depends(get_optional_user)) -> Dict[str, Any]:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def _predict_with_model(model: Any, url: str) -> Tuple[str, float, List[str]]:
    vector = [extract_features_vector(url)]
    _, risk_factors = analyze_url_signals(url)

    raw_pred = model.predict(vector)[0]
    if isinstance(raw_pred, str):
        is_malicious = raw_pred.strip().lower() in {"malicious", "phishing", "bad", "1", "true"}
    else:
        is_malicious = int(raw_pred) == 1

    confidence = 0.85
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(vector)[0]
        if len(probs) >= 2:
            mal_idx = 1
            if hasattr(model, "classes_"):
                classes = [str(c).lower() for c in model.classes_]
                for idx, label in enumerate(classes):
                    if label in {"malicious", "phishing", "bad", "1"}:
                        mal_idx = idx
                        break
            mal_prob = float(probs[mal_idx])
            confidence = mal_prob if is_malicious else (1.0 - mal_prob)

    prediction = "malicious" if is_malicious else "safe"
    return prediction, round(max(0.01, min(0.99, confidence)), 4), risk_factors


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    return HTMLResponse(content=DASHBOARD_HTML)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model_loaded=ML_MODEL is not None,
        model_path=LOADED_MODEL_NAME,
        mode="ml_model" if ML_MODEL is not None else "heuristic_fallback",
    )


@app.get("/metrics")
def prometheus_metrics() -> Response:
    if generate_latest is None:
        return Response(content="# prometheus-client not installed\n", media_type="text/plain")
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/auth/register", status_code=201)
def register(payload: AuthRequest) -> Dict[str, Any]:
    try:
        return create_user(payload.username.strip(), hash_password(payload.password))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists.")


@app.post("/auth/login")
def login(payload: AuthRequest) -> Dict[str, Any]:
    user = get_user_by_username(payload.username.strip())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = create_access_token(user["username"], user["role"])
    return {"access_token": token, "token_type": "bearer", "username": user["username"]}


@app.get("/rules")
def get_rules() -> List[Dict[str, Any]]:
    return list_rules()


@app.post("/rules", status_code=201)
def add_rule(payload: RuleCreate, user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    try:
        return create_rule(payload.pattern.strip(), payload.action, payload.reason.strip(), user["sub"])
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Rule pattern already exists.")


@app.put("/rules/{rule_id}")
def edit_rule(
    rule_id: int, payload: RuleUpdate, _user: Dict[str, Any] = Depends(require_user)
) -> Dict[str, Any]:
    updated = update_rule(rule_id, payload.action, payload.reason.strip())
    if not updated:
        raise HTTPException(status_code=404, detail="Rule not found.")
    return updated


@app.delete("/rules/{rule_id}")
def remove_rule(rule_id: int, _user: Dict[str, Any] = Depends(require_user)) -> Dict[str, bool]:
    if not delete_rule(rule_id):
        raise HTTPException(status_code=404, detail="Rule not found.")
    return {"deleted": True}


@app.get("/history")
def get_history(limit: int = 50) -> List[Dict[str, Any]]:
    return list_scans(limit=min(max(1, limit), 200))


@app.delete("/history/{scan_id}")
def remove_history_item(scan_id: int, _user: Dict[str, Any] = Depends(require_user)) -> Dict[str, bool]:
    if not delete_scan(scan_id):
        raise HTTPException(status_code=404, detail="Scan record not found.")
    return {"deleted": True}


@app.post("/predict", response_model=PredictResponse)
def predict_url(
    payload: PredictRequest, user: Optional[Dict[str, Any]] = Depends(get_optional_user)
) -> PredictResponse:
    started = time.perf_counter()
    normalized = normalize_url(payload.url)
    if not normalized:
        raise HTTPException(status_code=400, detail="A non-empty URL is required.")

    matched_rule = get_matching_rule(normalized)
    mode = "ml_model" if ML_MODEL is not None else "heuristic_fallback"

    if matched_rule:
        prediction = "malicious" if matched_rule["action"] == "block" else "safe"
        confidence = 0.99
        risk_factors = [f"Matched custom {matched_rule['action']} rule: {matched_rule['reason']}"]
        mode = "custom_rule"
    elif ML_MODEL is not None:
        try:
            prediction, confidence, risk_factors = _predict_with_model(ML_MODEL, normalized)
        except Exception as exc:
            logger.warning("Model inference error (%s); falling back to heuristics.", exc)
            prediction, confidence, risk_factors, _ = heuristic_predict(normalized)
            mode = "heuristic_fallback"
    else:
        prediction, confidence, risk_factors, _ = heuristic_predict(normalized)

    tip = _select_tip(prediction, risk_factors)
    scanned_by = user["sub"] if user else "anonymous"
    record_scan(normalized, prediction, confidence, payload.source, scanned_by)

    if PREDICTION_COUNTER is not None:
        PREDICTION_COUNTER.labels(verdict=prediction, mode=mode).inc()
    if PREDICTION_LATENCY is not None:
        PREDICTION_LATENCY.observe(time.perf_counter() - started)

    return PredictResponse(
        url=normalized,
        prediction=prediction,
        confidence=confidence,
        risk_factors=risk_factors,
        tip=tip,
    )
