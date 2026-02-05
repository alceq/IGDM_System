import sys
import os
import json

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'mercury-crm')))

try:
    from services.inbox_aggregator.normalizers.instagram import InstagramAdapter
    from services.inbox_aggregator.normalizers.linkedin import LinkedInAdapter
    from services.message_orchestrator.macro_engine.engine import MacroEngine
    from services.message_orchestrator.macro_engine.voice import VoiceMetadataGenerator
    from services.message_orchestrator.macro_engine.flow import FlowEngine, Flow, Step
    from ml_models.response_suggestion.suggester import ResponseSuggester
    
    # New Imports
    from services.message_orchestrator.spintax.advanced_spintax import AdvancedSpintax
    from services.message_orchestrator.spintax.fingerprint import ContentFingerprint
    from services.compliance.rate_limiter import SmartRateLimiter, RateLimitConfig
    from services.compliance.consent_manager import ConsentManager
    from services.compliance.content_filter import ContentFilter
except ImportError as e:
    print(f"Error importing modules: {e}")
    sys.exit(1)

def verify_inbox_adapters():
    print("\n--- Verifying Inbox Adapters ---")
    
    # 1. Instagram
    ig_data = {
        'mid': 'mig_123',
        'text': 'Hola, info precio?',
        'sender_id': 'user_99',
        'timestamp': 1678888888000
    }
    ig_adapter = InstagramAdapter()
    ig_msg = ig_adapter.normalize_message(ig_data)
    print(f"IG Normalized: [{ig_msg.platform.name}] {ig_msg.content.text} (Sender: {ig_msg.sender.id})")
    assert ig_msg.message_id == 'mig_123'
    
    # 2. LinkedIn
    li_data = {
        'id': 'urn:li:msg:456',
        'body': {'text': 'Hi, I saw your profile.'},
        'createdFrom': {'personURN': 'urn:li:person:abc'},
        'createdAt': 1679999999000
    }
    li_adapter = LinkedInAdapter()
    li_msg = li_adapter.normalize_message(li_data)
    print(f"LI Normalized: [{li_msg.platform.name}] {li_msg.content.text}")
    assert li_msg.platform.name == 'LINKEDIN'
    
    print("SUCCESS: Adapters normalized correctly.")

def verify_macro_engine():
    print("\n--- Verifying Macro Engine ---")
    engine = MacroEngine()
    
    template = "Hola {first_name} {random_emoji:happy}, {spintax:gracias|te agradezco} por escribir. {time_of_day}!"
    context = {"first_name": "Ana"}
    
    rendered = engine.render_macro(template, context)
    print(f"Template: {template}")
    print(f"Rendered: {rendered}")
    
    assert "Ana" in rendered
    assert "Hola" in rendered
    print("SUCCESS: Macros rendered with dynamic fields.")

def verify_voice_metadata():
    print("\n--- Verifying Voice Metadata ---")
    gen = VoiceMetadataGenerator()
    text = "Hola, me gustaría saber más sobre el producto que ofrecen en su web."
    meta = gen.generate_metadata(len(text))
    
    print(f"Text len: {len(text)} -> Duration: {meta.duration_ms}ms, Size: {meta.file_size_bytes} bytes")
    print(f"Waveform snippet: {meta.waveform[:5]}...")
    
    assert meta.duration_ms > 1000
    assert len(meta.waveform) > 0
    print("SUCCESS: Voice metadata generated.")

def verify_flow_engine():
    print("\n--- Verifying Flow Engine ---")
    flow = Flow(
        name="Pricing Flow",
        trigger="msg",
        steps=[
            Step(condition="message.startswith('Hola')", action='greet', params={}),
            Step(condition="'precio' in message", action='send_pricing', params={'id': 'price_sheet'}),
            Step(condition="default", action='fallback', params={})
        ]
    )
    
    engine = FlowEngine()
    
    # Case 1: Greeting
    ctx1 = {'message': "Hola, qué tal?", 'sentiment': 0.8}
    res1 = engine.execute_flow(flow, ctx1)
    print(f"Context 1 ({ctx1['message']}) -> Action: {res1['action']}")
    assert res1['action'] == 'greet'
    
    # Case 2: Pricing
    ctx2 = {'message': "Me das el precio?", 'sentiment': 0.5}
    res2 = engine.execute_flow(flow, ctx2)
    print(f"Context 2 ({ctx2['message']}) -> Action: {res2['action']}")
    assert res2['action'] == 'send_pricing'
    
    print("SUCCESS: Flow logic executed correctly.")

def verify_response_ai():
    print("\n--- Verifying Response AI ---")
    ai = ResponseSuggester()
    sug = ai.suggest_responses("dummy context")
    print("Suggestions:", json.dumps(sug, indent=2))
    assert len(sug) > 0
    print("SUCCESS: AI returned suggestions.")

def verify_spintax_v2():
    print("\n--- Verifying Spintax v2 ---")
    engine = AdvancedSpintax()
    template = "{Hola|{Buenos días|Qué tal}} amigo, {cómo estás|todo bien}?"
    
    variations = engine.generate_variations(template, num_variations=5, uniqueness_threshold=0.5)
    print(f"Template: {template}")
    print("Variations:")
    for v in variations:
        print(f" - {v}")
    
    assert len(variations) > 0
    print("SUCCESS: Nested spintax generated unique variations.")

def verify_compliance():
    print("\n--- Verifying Compliance Layer ---")
    
    # 1. Content Filter
    cf = ContentFilter()
    unsafe = "Click here to claim free money and be a winner!"
    is_safe = cf.validate_content(unsafe)
    print(f"Validating unsafe msg: '{unsafe}' -> Safe? {is_safe}")
    assert is_safe is False
    
    safe = "Hello, checking in on our project."
    is_safe_2 = cf.validate_content(safe)
    print(f"Validating safe msg: '{safe}' -> Safe? {is_safe_2}")
    assert is_safe_2 is True
    
    # 2. Consent Manager
    cm = ConsentManager()
    user = "+123456789"
    cm.process_opt_out(user, "STOP_CMD")
    can_msg = cm.check_consent(user)
    print(f"Checking consent for opted-out user {user}: {can_msg}")
    assert can_msg is False
    
    # 3. Rate Limiter
    rl = SmartRateLimiter()
    limits = {'global': RateLimitConfig(limit=2, window_seconds=60)}
    res1 = rl.check_and_consume({'global': 'sys'}, limits)
    res2 = rl.check_and_consume({'global': 'sys'}, limits)
    res3 = rl.check_and_consume({'global': 'sys'}, limits) # Should fail
    
    print(f"Rate Limit Requests: {res1}, {res2}, {res3} (Expected False)")
    assert res1 is True
    assert res2 is True
    assert res3 is False
    print("SUCCESS: Compliance checks passed.")

if __name__ == "__main__":
    verify_inbox_adapters()
    verify_macro_engine()
    verify_voice_metadata()
    verify_flow_engine()
    verify_response_ai()
    verify_spintax_v2()
    verify_compliance()
