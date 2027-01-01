"""API-only offline integration demo. Run seed, restart the server, then verify."""

import argparse
import os

import httpx


def scenario(world_id="harbor"):
    return {
        "definition": {
            "id": world_id,
            "name": "Harbor watch",
            "locations": ["square", "dock"],
            "seed": 0,
            "events": {"storm": {"emotions": {"fear": 0.3, "happiness": -0.1}}},
            "objects": [{"id": "bell", "name": "Warning bell", "location": "square"}],
        },
        "characters": [
            {
                "id": "mira",
                "name": "Mira",
                "personality": {"honesty": 0.95},
                "relationships": {"orin": {"trust": 0.9, "friendship": 0.8}},
                "goals": [{"id": "watch", "description": "Keep watch", "action": {"type": "IDLE"}}],
            },
            {
                "id": "orin",
                "name": "Orin",
                "personality": {"honesty": 0.9},
                "relationships": {"mira": {"trust": 0.9}},
            },
            {"id": "tess", "name": "Tess", "personality": {"honesty": 0.6}},
            {"id": "player", "name": "Visitor", "metadata": {"role": "Player"}},
        ],
    }


def seed(client, world_id="harbor"):
    def post(path, payload):
        response = client.post(path, json=payload)
        response.raise_for_status()
        return response.json()

    post("/v1/worlds", scenario(world_id))
    root = f"/v1/worlds/{world_id}"
    post(
        root + "/characters/mira/memories",
        {
            "content": "The spare beacon key is under my desk.",
            "memory_type": "secret",
            "secrecy_level": 0.7,
        },
    )
    post(
        root + "/characters/mira/rumors",
        {
            "rumor": {
                "id": "sails",
                "origin_agent_id": "mira",
                "about_agent_id": "tess",
                "content": "Tess saw unfamiliar sails beyond the harbor.",
                "timestamp": 0,
            }
        },
    )
    post(
        root + "/events",
        {
            "event": {
                "type": "storm",
                "description": "A storm is approaching the harbor.",
                "targets": ["mira", "orin", "tess"],
            }
        },
    )
    post(root + "/actions", {"actor_id": "mira", "action": {"type": "TALK", "target": "tess"}})
    post(root + "/actions", {"actor_id": "mira", "action": {"type": "TALK", "target": "orin"}})
    post(
        root + "/interactions",
        {"actor_id": "player", "target_id": "tess", "message": "I can help at the dock."},
    )
    post(root + "/ticks", {"count": 2})
    post(root + "/save", {})
    return verify(client, world_id)


def verify(client, world_id="harbor"):
    root = f"/v1/worlds/{world_id}"

    def get(path):
        response = client.get(root + path)
        response.raise_for_status()
        return response.json()

    state = get("")
    assert state["tick"] == 2
    mira = get("/characters/mira/debug")
    assert mira["emotions"]["fear"] > mira["definition"]["emotional_baselines"]["fear"]
    assert mira["relationships"]["orin"]["trust"] > 0.9
    assert any(m["memory_type"] == "secret" for m in get("/characters/orin/memories"))
    assert not any(m["memory_type"] == "secret" for m in get("/characters/tess/memories"))
    assert get("/characters/orin/knowledge")["rumors"]
    assert any("storm" in m["content"] for m in get("/characters/mira/memories?query=storm"))
    return {
        "world": world_id,
        "tick": state["tick"],
        "revision": state["revision"],
        "verified": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["seed", "verify"])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--world", default="harbor")
    args = parser.parse_args()
    with httpx.Client(
        base_url=args.url,
        headers={"Authorization": "Bearer " + os.environ["COGNICORE_ADMIN_TOKEN"]},
        timeout=30,
    ) as client:
        print((seed if args.mode == "seed" else verify)(client, args.world))
