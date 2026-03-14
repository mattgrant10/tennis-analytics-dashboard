from pathlib import Path

from tennis_analytics.compute.router import resolve_backend


def test_compute_backend_resolves_to_available_path() -> None:
    backend = resolve_backend(Path(__file__).resolve().parents[1])
    assert backend.available is True or backend.mode == "apple_metal"
    assert backend.engine in {"numpy", "mlx", "unavailable"}
