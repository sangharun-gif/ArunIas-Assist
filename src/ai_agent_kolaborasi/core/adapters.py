"""Adapters — thin re-export facade for backward compatibility.

All implementations moved to:
- config.py: shared constants, EST_COST_PER_1K, SOURCE_PRIORITY
- cost_tracker.py: CostTracker, estimate_cost
- circuit_breaker.py: CircuitBreaker, BreakerRegistry, default_breakers
- source_ranking.py: rank_online_sources, get_fallback_options
- fallback_chain.py: FallbackChain, dispatch_with_fallback
- sources.py: load_sources, available_sources, source_key, source_model
"""

# Config
from .config import (
    FREELLMPOOL_URL,
    OLLAMA_HOST,
    SOURCES_FILE,
    FALLBACK_FILE,
    MONTHLY_BUDGET_USD,
    MAX_CALLS_PER_MIN,
    EST_COST_PER_1K,
    DEFAULT_SOURCE_PRIORITY,
    DEFAULT_TIMEOUT,
    QUICK_TIMEOUT,
    HEALTH_CHECK_TIMEOUT,
)

# Cost tracking
from .cost_tracker import CostTracker, estimate_cost

# Backward compat alias
_estimate_cost = estimate_cost

# Circuit breaker
from .circuit_breaker import CircuitBreaker, BreakerRegistry, default_breakers

# Source ranking
from .source_ranking import rank_online_sources, get_fallback_options, SOURCE_PRIORITY

# Fallback chain
from .fallback_chain import FallbackChain, dispatch_with_fallback, DispatchResult

# Providers (core functions)
from .providers import (
    freellmpool_generate,
    perchance_generate,
    freellmpool_models,
    ollama_generate,
    openai_compatible,
)

# Source utilities
from .sources import (
    load_sources,
    available_sources,
    source_key,
    source_model,
    validate_sources,
    validate_sources_file,
    validate_source,
    validate,
)

# Utilities
from .ssl_utils import _SSL
from .error_formatter import _fmt_err

# Re-export core functions used by other modules
__all__ = [
    # Config
    "FREELLMPOOL_URL",
    "OLLAMA_HOST",
    "SOURCES_FILE",
    "FALLBACK_FILE",
    "MONTHLY_BUDGET_USD",
    "MAX_CALLS_PER_MIN",
    "EST_COST_PER_1K",
    "DEFAULT_SOURCE_PRIORITY",
    "DEFAULT_TIMEOUT",
    "QUICK_TIMEOUT",
    "HEALTH_CHECK_TIMEOUT",
    # Cost
    "CostTracker",
    "estimate_cost",
    "_estimate_cost",
    # Breakers
    "CircuitBreaker",
    "BreakerRegistry",
    "default_breakers",
    # Ranking
    "rank_online_sources",
    "get_fallback_options",
    "SOURCE_PRIORITY",
    # Fallback
    "FallbackChain",
    "dispatch_with_fallback",
    "DispatchResult",
    # Providers
    "freellmpool_generate",
    "perchance_generate",
    "freellmpool_models",
    "ollama_generate",
    "openai_compatible",
    # Source utils
    "load_sources",
    "available_sources",
    "source_key",
    "source_model",
    "validate_sources",
    "validate_sources_file",
    "validate_source",
    "validate",
    # Utils
    "_SSL",
    "_fmt_err",
    # Cloud
    "cloud_generate",
]


def cloud_generate(model: str, prompt: str) -> str:
    key = __import__("os").environ.get("OPENAI_API_KEY")
    if not key:
        return "[cloud] Tidak ada OPENAI_API_KEY — adapter cloud nonaktif."
    base = __import__("os").environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    return openai_compatible(base, key, model, prompt)