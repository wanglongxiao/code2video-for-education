"""Provider-returned usage accounting; missing token counters stay unknown."""
from __future__ import annotations


def usage_summary(prepared):
    groups = {"image": list(prepared.get("scene_artwork", {}).values()),
              "speech": prepared.get("speech", []),
              "translation": prepared.get("localization", []),
              "planning": prepared.get("input_compilation", {}).get("planning", [])}
    seen = set()
    result = {}
    for kind, assets in groups.items():
        unique = []
        for asset in assets:
            identifier = asset.get("job_id")
            if identifier in seen:
                continue
            seen.add(identifier)
            unique.append(asset)
        new = [asset for asset in unique if not asset.get("cache_hit", False)]
        external = [asset for asset in new if asset.get("provider") != "macos"]
        totals = [asset.get("usage", {}).get("total_tokens") for asset in external]
        returned = [item for item in totals if isinstance(item, int) and not isinstance(item, bool)]
        result[kind] = {"unique_jobs": len(unique), "new_calls": len(new),
                        "cache_hits": len(unique) - len(new),
                        "external_model_calls": len(external),
                        "local_synthesis_calls": len(new) - len(external),
                        "calls_with_token_usage": len(returned),
                        "reported_total_tokens": sum(returned) if returned else None,
                        "token_usage_complete": len(returned) == len(external),
                        "request_ids": [asset.get("request_id") for asset in external]}
    totals = [group["reported_total_tokens"] for group in result.values()
              if group["reported_total_tokens"] is not None]
    result["reported_token_sum"] = sum(totals) if totals else None
    result["all_token_usage_complete"] = all(group["token_usage_complete"]
                                            for group in result.values() if isinstance(group, dict))
    scenes = prepared["lesson"]["scenes"]
    result["speech_text_characters"] = sum(len(scene["narration"]) for scene in scenes)
    result["speech_text_words"] = sum(len(scene["narration"].split()) for scene in scenes)
    result["speech_audio_seconds"] = round(sum(asset["measurements"]["duration_seconds"]
                                                for asset in groups["speech"]), 4)
    result["llm_planning_or_translation_calls"] = (result["translation"]["external_model_calls"]
                                                  + result["planning"]["external_model_calls"])
    return result
