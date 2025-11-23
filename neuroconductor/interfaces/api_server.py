"""
REST API Server
Provides HTTP API for external tools to interact with NeuroConductor
"""

import asyncio
from typing import Optional, Dict, Any, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from loguru import logger


# Request/Response models
class StateResponse(BaseModel):
    focus_score: float
    relaxation_score: float
    creativity_score: float
    fatigue_score: float
    dominant_state: str
    signal_quality: float
    timestamp: float


class BandPowersResponse(BaseModel):
    delta: float
    theta: float
    alpha: float
    beta: float
    gamma: float


class CalibrationRequest(BaseModel):
    duration: int = 60
    state: str = "rest"


class ThresholdRequest(BaseModel):
    pattern: str
    threshold: float


class TrainPatternRequest(BaseModel):
    name: str
    samples: int = 20


class WorkflowRequest(BaseModel):
    workflow: str


class CommandHistory(BaseModel):
    name: str
    timestamp: float
    success: bool
    message: str


# Global state (would be injected in real implementation)
_app_state: Dict[str, Any] = {
    'muse': None,
    'processor': None,
    'analyzer': None,
    'detector': None,
    'conductor': None,
    'workflow_engine': None,
    'websocket_clients': [],
}


def create_app(
    muse=None,
    processor=None,
    analyzer=None,
    detector=None,
    conductor=None,
    workflow_engine=None
) -> FastAPI:
    """
    Create FastAPI application with injected dependencies

    Args:
        muse: MuseConnector instance
        processor: SignalProcessor instance
        analyzer: StateAnalyzer instance
        detector: PatternDetector instance
        conductor: AIConductor instance
        workflow_engine: WorkflowEngine instance

    Returns:
        Configured FastAPI app
    """
    # Store dependencies
    _app_state.update({
        'muse': muse,
        'processor': processor,
        'analyzer': analyzer,
        'detector': detector,
        'conductor': conductor,
        'workflow_engine': workflow_engine,
    })

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup
        logger.info("API server starting up")
        yield
        # Shutdown
        logger.info("API server shutting down")

    app = FastAPI(
        title="NeuroConductor API",
        description="Brain-Computer Interface REST API",
        version="0.1.0",
        lifespan=lifespan
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    @app.get("/")
    async def root():
        return {
            "name": "NeuroConductor API",
            "version": "0.1.0",
            "status": "running"
        }

    @app.get("/api/v1/state", response_model=StateResponse)
    async def get_state():
        """Get current mental state"""
        analyzer = _app_state.get('analyzer')
        if not analyzer:
            raise HTTPException(status_code=503, detail="Analyzer not available")

        # Get latest state from analyzer history
        state = analyzer.get_average_state(window=3)

        return StateResponse(
            focus_score=state.focus_score,
            relaxation_score=state.relaxation_score,
            creativity_score=state.creativity_score,
            fatigue_score=state.fatigue_score,
            dominant_state=state.dominant_state,
            signal_quality=state.signal_quality,
            timestamp=state.timestamp,
        )

    @app.get("/api/v1/bands", response_model=BandPowersResponse)
    async def get_bands():
        """Get current frequency band powers"""
        analyzer = _app_state.get('analyzer')
        if not analyzer:
            raise HTTPException(status_code=503, detail="Analyzer not available")

        state = analyzer.get_average_state(window=1)

        if state.band_powers:
            return BandPowersResponse(
                delta=state.band_powers.delta_relative,
                theta=state.band_powers.theta_relative,
                alpha=state.band_powers.alpha_relative,
                beta=state.band_powers.beta_relative,
                gamma=state.band_powers.gamma_relative,
            )

        return BandPowersResponse(
            delta=0.0, theta=0.0, alpha=0.0, beta=0.0, gamma=0.0
        )

    @app.get("/api/v1/history")
    async def get_history(limit: int = 100) -> List[CommandHistory]:
        """Get command execution history"""
        detector = _app_state.get('detector')
        if not detector:
            return []

        history = detector.get_history(limit=limit)

        return [
            CommandHistory(
                name=p.name,
                timestamp=p.timestamp,
                success=True,
                message=f"Confidence: {p.confidence:.2f}"
            )
            for p in history
        ]

    @app.post("/api/v1/calibrate")
    async def start_calibration(request: CalibrationRequest):
        """Start calibration session"""
        # Would trigger calibration routine
        return {
            "status": "started",
            "duration": request.duration,
            "state": request.state
        }

    @app.post("/api/v1/threshold")
    async def set_threshold(request: ThresholdRequest):
        """Set pattern detection threshold"""
        detector = _app_state.get('detector')
        if not detector:
            raise HTTPException(status_code=503, detail="Detector not available")

        detector.set_threshold(request.pattern, request.threshold)

        return {
            "status": "updated",
            "pattern": request.pattern,
            "threshold": request.threshold
        }

    @app.post("/api/v1/train")
    async def train_pattern(request: TrainPatternRequest):
        """Train a custom pattern"""
        # Would start pattern training
        return {
            "status": "started",
            "pattern": request.name,
            "samples": request.samples
        }

    @app.get("/api/v1/focus")
    async def get_focus_score():
        """Get current focus score (0-100)"""
        analyzer = _app_state.get('analyzer')
        if not analyzer:
            raise HTTPException(status_code=503, detail="Analyzer not available")

        state = analyzer.get_average_state(window=3)

        return {"score": int(state.focus_score * 100)}

    @app.get("/api/v1/relaxation")
    async def get_relaxation_score():
        """Get current relaxation score (0-100)"""
        analyzer = _app_state.get('analyzer')
        if not analyzer:
            raise HTTPException(status_code=503, detail="Analyzer not available")

        state = analyzer.get_average_state(window=3)

        return {"score": int(state.relaxation_score * 100)}

    @app.get("/api/v1/workflows")
    async def get_workflows():
        """Get available workflows"""
        engine = _app_state.get('workflow_engine')
        if not engine:
            return {"workflows": []}

        workflows = []
        for name, wf in engine.workflows.items():
            info = engine.get_workflow_info(name)
            workflows.append(info)

        return {"workflows": workflows}

    @app.post("/api/v1/workflow/start")
    async def start_workflow(request: WorkflowRequest):
        """Start a workflow"""
        engine = _app_state.get('workflow_engine')
        if not engine:
            raise HTTPException(status_code=503, detail="Workflow engine not available")

        success = await engine.trigger(request.workflow)

        if success:
            return {"status": "started", "workflow": request.workflow}
        else:
            raise HTTPException(status_code=400, detail="Failed to start workflow")

    @app.post("/api/v1/workflow/stop")
    async def stop_workflow(request: WorkflowRequest):
        """Stop a workflow"""
        engine = _app_state.get('workflow_engine')
        if not engine:
            raise HTTPException(status_code=503, detail="Workflow engine not available")

        success = await engine.stop(request.workflow)

        if success:
            return {"status": "stopped", "workflow": request.workflow}
        else:
            raise HTTPException(status_code=400, detail="Workflow not active")

    @app.get("/api/v1/connection")
    async def get_connection_status():
        """Get Muse connection status"""
        muse = _app_state.get('muse')

        if not muse:
            return {"connected": False, "quality": 0}

        return {
            "connected": muse.connected,
            "quality": muse.connection_quality,
            "samples_received": muse.samples_received,
        }

    @app.websocket("/api/v1/stream")
    async def websocket_stream(websocket: WebSocket):
        """WebSocket endpoint for real-time streaming"""
        await websocket.accept()
        _app_state['websocket_clients'].append(websocket)

        try:
            while True:
                # Send state updates
                analyzer = _app_state.get('analyzer')
                if analyzer:
                    state = analyzer.get_average_state(window=1)
                    await websocket.send_json({
                        "type": "state",
                        "data": state.to_dict()
                    })

                await asyncio.sleep(0.1)  # 10 Hz updates

        except WebSocketDisconnect:
            _app_state['websocket_clients'].remove(websocket)

    return app


class APIServer:
    """
    API Server wrapper for NeuroConductor

    Manages the FastAPI server lifecycle
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8000,
        **dependencies
    ):
        self.host = host
        self.port = port
        self.app = create_app(**dependencies)
        self._server = None

    async def start(self):
        """Start the API server"""
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="info"
        )

        self._server = uvicorn.Server(config)

        logger.info(f"Starting API server at http://{self.host}:{self.port}")
        await self._server.serve()

    def run(self):
        """Run the server (blocking)"""
        uvicorn.run(
            self.app,
            host=self.host,
            port=self.port,
            log_level="info"
        )

    async def stop(self):
        """Stop the API server"""
        if self._server:
            self._server.should_exit = True
            logger.info("API server stopped")

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all WebSocket clients"""
        clients = _app_state.get('websocket_clients', [])

        for client in clients:
            try:
                await client.send_json(message)
            except Exception:
                pass  # Client disconnected


# Main entry point for standalone server
def main():
    """Run API server standalone"""
    import argparse

    parser = argparse.ArgumentParser(description='NeuroConductor API Server')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind')
    parser.add_argument('--port', type=int, default=8000, help='Port to bind')

    args = parser.parse_args()

    server = APIServer(host=args.host, port=args.port)
    server.run()


if __name__ == "__main__":
    main()
