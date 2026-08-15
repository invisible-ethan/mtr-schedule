"""Capture Hong Kong MTR next-train arrivals from the public DATA.GOV.HK API."""

from .client import MtrApiError, NextTrain, get_schedule, next_trains

__all__ = ["MtrApiError", "NextTrain", "get_schedule", "next_trains"]
