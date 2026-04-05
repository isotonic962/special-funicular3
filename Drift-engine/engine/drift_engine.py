import requests
from .analyze import DriftAnalyzer
from .drift import DriftScorer
from .drift_state import DriftState
from .drift_modes import DriftModeClassifier
from .behavior import BehaviorController
from .quadrant import QuadrantClassifier
from .rolling_baseline import RollingBaseline
from .recovery import DriftRecovery


class LocalModelClient:
    def __init__(self, base_url="http://127.0.0.1:8080/v1", model="qwen2.5-3b-instruct-q4_k_m"):
        self.base_url = base_url
        self.model = model

    def chat(self, messages, temperature=0.7, repeat_penalty=1.1):
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "repeat_penalty": repeat_penalty
        }
        r = requests.post(f"{self.base_url}/chat/completions", json=payload)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


class DriftEngine:
    def __init__(self, model_client, alpha=0.3, stable_threshold=5, critical_threshold=12):
        self.model = model_client
        self.analyzer = DriftAnalyzer()
        self.scorer = DriftScorer()
        self.state = DriftState(alpha=alpha)
        self.classifier = DriftModeClassifier(
            stable_threshold=stable_threshold,
            critical_threshold=critical_threshold
        )
        self.behavior = BehaviorController()
        self.recovery = DriftRecovery(anchor=0.0, decay=0.05)
        self.quadrant = QuadrantClassifier()
        self.baseline = RollingBaseline()

    def process(self, text, messages=None):
        # 1. Generate raw model response
        if messages is None:
            messages = [{"role": "user", "content": text}]
        params, action, avg_vol, avg_ent = self.baseline.recommend()
        response_text = self.model.chat(messages, **params)

        # 2. Extract sentiment, volatility, entropy
        analysis = self.analyzer.analyze(response_text)

        # 3. Compute drift score
        drift_info = self.scorer.score(analysis)
        drift_score = drift_info["drift_score"]

        # 4a. Update temporal drift state
        state_value = self.state.update(drift_score)

        # 4b. Apply recovery toward anchor
        state_value = self.recovery.apply(state_value)

        # 5. Classify mode (stable / unstable / critical)
        mode = self.classifier.classify(drift_score)
        quadrant = self.quadrant.classify(analysis["volatility"], analysis["entropy"])

        # 6. Apply behavioral modulation
        modulated = self.behavior.respond(mode, response_text)

        # 7. Return structured engine output
        return {
            "analysis": analysis,
            "drift_components": drift_info,
            "state": state_value,
            "mode": mode,
            "raw_response": response_text,
            "response": modulated,
            "quadrant": quadrant,
            "baseline_action": action
        }


# ---------------------------------------------------------
# CLEAN, CORRECT __main__ BLOCK WITH REPL
# ---------------------------------------------------------

if __name__ == "__main__":
    model_client = LocalModelClient(
        base_url="http://127.0.0.1:8080/v1",
        model="qwen2.5-3b-instruct-q4_k_m"
    )

    engine = DriftEngine(model_client=model_client)

    # Initial greeting
    result = engine.process("Hello there")
    print(result["response"])

    # Interactive loop
    while True:
        user_input = input("> ")
        if user_input.strip().lower() in ["exit", "quit"]:
            break

        result = engine.process(user_input)
        print(result["response"])




        


