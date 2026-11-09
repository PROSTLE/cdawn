"""C-DAWN Stage 2: resilient BVLOS search-and-rescue swarm (PUSHPAK GC-1, Stage 2).

Package map (docs/05_BUILD_PHASES.md):
    config/    the only module that reads the world (docs/04)
    twin/      the digital-twin simulator; the only place ground truth lives
    comms/     link model, router, store-and-forward
    autonomy/  belief, tasking, relays, energy, safety, health, mission FSM
    backends/  Backend interface (twin, uavsim)
    eval/      metrics, batch, tuning
    server/    console backend (FastAPI + WebSocket)
"""

__version__ = "0.1.0"
