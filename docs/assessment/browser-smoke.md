# Browser baseline — 2026-12-31

Tested the unchanged game using the in-app Chromium browser at 1280×720, with the Vite server bound to `127.0.0.1:5173`. Sandbox-local requests originally failed; the approved server outside the sandbox returned HTTP 200 and loaded successfully. No API key was entered.

Observed path:

1. Startup overlay displayed; Start Investigation revealed a rendered room and five primitive NPCs.
2. Selected Dorian in the 3D scene; camera approached and the diagnostics panel updated.
3. Asked for an alibi; actions changed from 3/3 to 2/3, dialogue completed, memory updated and trust increased from 0.30 to 0.35.
4. End Day showed a gossip report pointing to the Parlor; Wake Up advanced the visible HUD to Day 2 and reset actions.
5. Notebook → Search Location → Parlor found Maren's Belonging, consumed an action and disabled that searched room.
6. Selected Maren in Accuse, attached the physical clue and confirmed. The game showed “Ending: The Truth Comes Out”.
7. Investigate Again returned to Day 1, 3/3 actions and unselected NPC state.

Console error/warning queries returned empty lists on this path. Screenshots of the main room, dialogue and ending were captured and visually inspected in the tool output. The scene has harsh point-light shadows and simple cylinder/sphere characters, with a large persistent diagnostics panel. This establishes basic rendering and the happy-path loop, not cinematic quality or a performance budget.

Not covered: all four endings, mobile layout, keyboard-only navigation, accessibility, WebGL context loss, offline CDN failure, long-session GPU resource growth, races during pending dialogue, real provider integrations, or frame-time benchmarks. Separate Node/Python probes reproduce the correctness findings in the main assessment without changing game source.

The temporary server was stopped after testing; no user browser settings were changed.
