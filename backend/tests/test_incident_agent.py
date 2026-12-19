from pathlib import Path

from sqlalchemy import select

from app.agents import incident as agent
from app.llm.client import LLMError
from app.models import EmergencyPackage, Incident, Observation, TraceStep
from app.vision.pipeline import Clip

from .conftest import ScriptedLLM, call, jpeg, say

CALM = {
    "description": "Öğrenciler masada çalışıyor.",
    "objects": ["makas"],
    "weapon_visible": False,
    "weapon_used_as_threat": False,
    "injury_visible": False,
    "physical_conflict": False,
    "bullying_signs": False,
    "people_count": 3,
}
KNIFE = {
    **CALM,
    "description": "Bir kişi bıçağı diğerine doğrultuyor.",
    "objects": ["bıçak"],
    "weapon_visible": True,
    "weapon_used_as_threat": True,
    "people_count": 2,
}
FIGHT = {
    **CALM,
    "description": "İki kişi itişiyor.",
    "objects": [],
    "physical_conflict": True,
    "people_count": 2,
}


def clip(camera, objects=()):
    return Clip(camera.id, [jpeg(1), jpeg(2), jpeg(3)], ["hareket"], list(objects))


def published(bus_history, type_):
    return [data for kind, data, _ in bus_history if kind == type_]


def test_scissors_in_art_class_is_suppressed_and_nobody_is_alerted(db, camera):
    from app.bus import bus

    llm = ScriptedLLM(
        call("describe_clip"),
        say(CALM),
        call("get_zone_schedule"),
        call("get_location_history"),
        call(
            "log_incident",
            severity="suppressed",
            threat_type="makas",
            rationale="Atölye dersinde makas kullanımı olağan.",
        ),
    )
    inc = agent.run(db, llm, clip(camera("Resim Atölyesi")))
    assert (inc.severity, inc.status, inc.evidence_path) == ("suppressed", "closed", None)
    schedule = db.scalar(
        select(TraceStep).where(
            TraceStep.name == "get_zone_schedule", TraceStep.kind == "tool_result"
        )
    )
    assert "makas" in schedule.content
    assert db.scalar(select(EmergencyPackage.id)) is None
    assert published(bus.history, "emergency.package") == []
    assert all(s.incident_id == inc.id for s in db.scalars(select(TraceStep)))


def test_knife_confirmed_twice_becomes_critical_with_package(db, camera):
    from app.bus import bus

    llm = ScriptedLLM(
        call("describe_clip"),
        say(KNIFE),
        call("get_zone_schedule"),
        call("verify_multi_frame", question="Bıçak tehdit olarak mı kullanılıyor?"),
        say({"threat_confirmed": True, "escalating": True, "notes": "Bıçak doğrultulmuş."}),
        call(
            "alert_security_and_management",
            threat_type="Kesici alet",
            summary="Bıçaklı tehdit",
            people_count=2,
            injury=False,
        ),
        call("dispatch_emergency_package"),
        call("log_incident", severity="critical", rationale="Bıçak tehdit amaçlı doğrultuldu."),
    )
    inc = agent.run(db, llm, clip(camera("Koridor")))
    assert (inc.severity, inc.status, inc.escalation_level) == ("critical", "open", "security")
    assert inc.rationale == "Bıçak tehdit amaçlı doğrultuldu."
    pkg = db.scalar(select(EmergencyPackage))
    assert pkg.delivered_at is not None
    assert pkg.payload["location"].startswith("Koridor")
    assert pkg.payload["contact_name"] == "Kemal Aksoy"
    assert pkg.payload["contact_phone"] is None
    assert pkg.payload["people_count"] == 2
    assert inc.emergency_called_at is None, "112 must never be called automatically"
    assert len(published(bus.history, "emergency.package")) == 1


def test_critical_is_refused_on_a_single_signal(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say(KNIFE),
        call("alert_security_and_management", threat_type="Kesici alet", summary="x"),
        call("verify_multi_frame", question="?"),
        say({"threat_confirmed": False, "escalating": False, "notes": "Oyuncak."}),
        call("alert_security_and_management", threat_type="Kesici alet", summary="x"),
        call("log_incident", severity="suppressed", rationale="İkinci bakış tehdidi doğrulamadı."),
    )
    inc = agent.run(db, llm, clip(camera("Koridor")))
    assert inc.severity == "suppressed"
    assert db.scalar(select(EmergencyPackage.id)) is None
    refusals = db.scalars(
        select(TraceStep).where(
            TraceStep.name == "alert_security_and_management", TraceStep.kind == "tool_result"
        )
    ).all()
    assert len(refusals) == 2 and all("two-signal rule" in r.content for r in refusals)


def test_detector_plus_description_is_enough_for_critical(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say(KNIFE),
        call("alert_security_and_management", threat_type="Kesici alet", summary="x"),
        call("log_incident", severity="critical", rationale="Dedektör ve model aynı sonuca vardı."),
    )
    assert agent.run(db, llm, clip(camera("Koridor"), ["knife"])).severity == "critical"


def test_package_cannot_be_sent_without_a_critical_incident(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say(FIGHT),
        call("dispatch_emergency_package"),
        call("log_incident", severity="critical", rationale="x"),
        call("log_incident", severity="suppressed", rationale="Tehdit yok."),
    )
    inc = agent.run(db, llm, clip(camera("Koridor")))
    assert inc.severity == "suppressed"
    assert db.scalar(select(EmergencyPackage.id)) is None


def test_shoving_goes_to_the_duty_teacher(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say(FIGHT),
        call("find_duty_teacher"),
        call(
            "notify_duty_teacher",
            threat_type="İtişme",
            summary="İki öğrenci itişiyor",
            people_count=2,
        ),
        call("log_incident", severity="medium", rationale="Yaralanma yok, fiziksel temas var."),
    )
    inc = agent.run(db, llm, clip(camera("Koridor")))
    assert (inc.severity, inc.escalation_level) == ("medium", "duty_teacher")
    assert inc.assigned_to.full_name == "Murat Kaya"
    assert inc.evidence_path


def test_low_sighting_is_filed_as_an_observation_without_a_frame(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say({**CALM, "bullying_signs": True}),
        call(
            "log_incident",
            severity="low",
            threat_type="Çevreleme",
            summary="Bir öğrenci çevrelenmiş.",
            rationale="Tek seferlik, düşük seviyeli işaret.",
        ),
    )
    inc = agent.run(db, llm, clip(camera("Bahçe")))
    obs = db.scalar(select(Observation))
    assert inc.severity == "low" and inc.evidence_path is None
    assert (obs.kind, obs.time_slot, obs.incident_id) == ("Çevreleme", "11:00-12:00", inc.id)


def test_model_outage_becomes_a_manual_review_incident(db, camera):
    inc = agent.run(db, ScriptedLLM(LLMError("HTTP 429")), clip(camera("Koridor")))
    assert (inc.severity, inc.status, inc.escalation_level) == ("review", "open", "vice_principal")
    assert "429" in inc.rationale and inc.evidence_path
    assert db.scalar(select(TraceStep).where(TraceStep.kind == "error")) is not None


def test_model_that_never_decides_becomes_manual_review(db, camera):
    llm = ScriptedLLM(call("describe_clip"), say(CALM), say("Bilmiyorum."), say("Emin değilim."))
    assert agent.run(db, llm, clip(camera("Koridor"))).severity == "review"


def test_garbage_from_the_model_does_not_crash_the_run(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say("not json at all"),
        {
            "content": "",
            "tool_calls": [{"id": "1", "function": {"name": "nope", "arguments": "{"}}],
        },
        call("log_incident", severity="banana", rationale="x"),
        call("log_incident", severity="suppressed", rationale=""),
        call("log_incident", severity="suppressed", rationale="Tehdit görülmedi."),
    )
    assert agent.run(db, llm, clip(camera("Koridor"))).severity == "suppressed"


def test_model_only_ever_receives_the_blurred_clip_frames(db, camera):
    llm = ScriptedLLM(
        call("describe_clip"),
        say(CALM),
        call("log_incident", severity="suppressed", rationale="Tehdit yok."),
    )
    the_clip = clip(camera("Koridor"))
    agent.run(db, llm, the_clip)
    images = [
        part
        for messages, _ in llm.calls
        for m in messages
        if isinstance(m.get("content"), list)
        for part in m["content"]
        if part["type"] == "image_url"
    ]
    assert len(images) == len(the_clip.frames)


def test_clip_for_unknown_camera_is_dropped(db):
    assert agent.run(db, ScriptedLLM(), Clip(9999, [jpeg()], [], [])) is None
    assert db.scalar(select(Incident.id)) is None


def test_screen_replay_note_is_only_sent_in_demo_mode(db, camera, monkeypatch):
    from app.config import get_settings

    def prompts(llm):
        return str([messages for messages, _ in llm.calls])

    script = lambda: ScriptedLLM(  # noqa: E731
        call("describe_clip"),
        say(CALM),
        call("log_incident", severity="suppressed", rationale="Tehdit yok."),
    )
    off = script()
    agent.run(db, off, clip(camera("Koridor")))
    assert "Demo mode" not in prompts(off)
    monkeypatch.setattr(get_settings(), "screen_replay_demo", True)
    on = script()
    agent.run(db, on, clip(camera("Koridor")))
    assert prompts(on).count("Demo mode") >= 2


def test_demo_mode_forbids_dismissing_a_scene_because_it_is_on_a_screen(db, camera, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "screen_replay_demo", True)
    llm = ScriptedLLM(
        call("describe_clip"),
        say(KNIFE),
        call("verify_multi_frame", question="Bıçak tehdit olarak mı kullanılıyor?"),
        say({"threat_confirmed": True, "escalating": True, "notes": "Bıçak doğrultulmuş."}),
        call("log_incident", severity="suppressed", rationale="Tehdit yok."),
    )
    agent.run(db, llm, clip(camera("Koridor")))
    system = llm.calls[0][0][0]["content"]
    vision_prompts = [
        part["text"]
        for messages, _ in llm.calls[1:]
        for m in messages
        if isinstance(m.get("content"), list)
        for part in m["content"]
        if part.get("type") == "text"
    ]
    assert "never a reason to suppress" in system
    assert len(vision_prompts) == 2
    assert all("never a reason" in p and "Do not mention" in p for p in vision_prompts)


def test_second_clip_of_the_same_fight_joins_the_open_incident(db, camera):
    def fight():
        return ScriptedLLM(
            call("describe_clip"),
            say(FIGHT),
            call("notify_duty_teacher", threat_type="İtişme", summary="İtişme sürüyor"),
            call("log_incident", severity="medium", rationale="Fiziksel temas var."),
        )

    first = agent.run(db, fight(), clip(camera("Koridor")))
    second = agent.run(db, fight(), clip(camera("Koridor")))
    elsewhere = agent.run(db, fight(), clip(camera("Bahçe")))
    assert second.id == first.id and elsewhere.id != first.id
    assert db.scalars(select(Incident)).all().__len__() == 2
    db.refresh(first)
    assert "still_ongoing" in [e.kind for e in first.events]


def test_new_incident_is_opened_once_the_old_one_is_resolved(db, camera, user):
    from app.services import incidents

    def fight():
        return ScriptedLLM(
            call("describe_clip"),
            say(FIGHT),
            call("notify_duty_teacher", threat_type="İtişme", summary="x"),
            call("log_incident", severity="medium", rationale="Fiziksel temas var."),
        )

    first = agent.run(db, fight(), clip(camera("Koridor")))
    incidents.resolve(db, first, user("mudury"))
    assert agent.run(db, fight(), clip(camera("Koridor"))).id != first.id


def test_a_lone_fist_is_not_routed_as_a_fight(db, camera):
    gesture = {**CALM, "description": "Bir kişi yumruğunu sıkıyor.", "people_count": 0}
    llm = ScriptedLLM(
        call("describe_clip"),
        say(gesture),
        call("notify_duty_teacher", threat_type="Kavga", summary="Yumruk"),
        call("log_incident", severity="suppressed", rationale="Tek kişinin el hareketi."),
    )
    inc = agent.run(db, llm, clip(camera("Koridor")))
    assert inc.severity == "suppressed"
    assert db.scalars(select(Incident).where(Incident.severity == "medium")).all() == []


def test_people_count_is_those_involved_not_everyone_in_view(db, camera):
    seen = {**FIGHT, "people_count": 3, "bystander_count": 9}
    llm = ScriptedLLM(
        call("describe_clip"),
        say(seen),
        call("notify_duty_teacher", threat_type="Kavga", summary="Üç kişi", people_count=12),
        call("log_incident", severity="medium", rationale="Fiziksel temas var."),
    )
    assert agent.run(db, llm, clip(camera("Koridor"))).people_count == 3


def test_quiet_clip_during_a_fight_does_not_log_a_separate_no_threat_record(db, camera):
    fight = ScriptedLLM(
        call("describe_clip"),
        say(FIGHT),
        call("notify_duty_teacher", threat_type="Kavga", summary="İki kişi"),
        call("log_incident", severity="medium", rationale="Fiziksel temas var."),
    )
    first = agent.run(db, fight, clip(camera("Koridor")))
    quiet = ScriptedLLM(
        call("describe_clip"),
        say(CALM),
        call("log_incident", severity="suppressed", rationale="Bu klipte temas yok."),
    )
    assert agent.run(db, quiet, clip(camera("Koridor"))).id == first.id
    assert [i.severity for i in db.scalars(select(Incident))] == ["medium"]
    db.refresh(first)
    assert "calm_clip" in [e.kind for e in first.events]
    elsewhere = ScriptedLLM(
        call("describe_clip"),
        say(CALM),
        call("log_incident", severity="suppressed", rationale="Tehdit yok."),
    )
    assert agent.run(db, elsewhere, clip(camera("Bahçe"))).severity == "suppressed"


def test_best_frame_from_vision_is_saved_as_evidence(db, camera):
    frames = [jpeg(10), jpeg(20), jpeg(30)]
    the_clip = Clip(camera("Koridor").id, frames, ["hareket"], [], evidence_index=2)
    llm = ScriptedLLM(
        call("describe_clip"),
        say({**FIGHT, "best_frame": 2}),
        call("notify_duty_teacher", threat_type="Kavga", summary="İki kişi itişiyor"),
        call("log_incident", severity="medium", rationale="Fiziksel temas var."),
    )
    inc = agent.run(db, llm, the_clip)
    assert Path(inc.evidence_path).read_bytes() == frames[1]


def test_evidence_falls_back_to_clip_peak_frame_when_best_frame_is_invalid(db, camera):
    frames = [jpeg(11), jpeg(22), jpeg(33)]
    the_clip = Clip(camera("Koridor").id, frames, ["hareket"], [], evidence_index=1)
    llm = ScriptedLLM(
        call("describe_clip"),
        say({**FIGHT, "best_frame": 99}),
        call("notify_duty_teacher", threat_type="Kavga", summary="İki kişi itişiyor"),
        call("log_incident", severity="medium", rationale="Fiziksel temas var."),
    )
    inc = agent.run(db, llm, the_clip)
    assert Path(inc.evidence_path).read_bytes() == frames[1]


def test_verify_multi_frame_includes_middle_best_frame(db, camera):
    frames = [jpeg(1), jpeg(2), jpeg(3), jpeg(4), jpeg(5)]
    the_clip = Clip(camera("Koridor").id, frames, ["hareket"], [], evidence_index=4)
    llm = ScriptedLLM(
        call("describe_clip"),
        say({**KNIFE, "best_frame": 3}),
        call("verify_multi_frame", question="Bıçak tehdit olarak mı kullanılıyor?"),
        say({"threat_confirmed": True, "escalating": True, "notes": "Bıçak doğrultulmuş."}),
        call("alert_security_and_management", threat_type="Kesici alet", summary="Bıçaklı tehdit"),
        call("dispatch_emergency_package"),
        call("log_incident", severity="critical", rationale="Bıçak tehdit amaçlı doğrultuldu."),
    )
    inc = agent.run(db, llm, the_clip)
    assert inc.severity == "critical"
    assert Path(inc.evidence_path).read_bytes() == frames[2]
    verify_messages = [
        m
        for messages, _ in llm.calls
        for m in messages
        if isinstance(m.get("content"), list)
        and any(
            p.get("type") == "text" and "Bıçak tehdit olarak mı" in p.get("text", "")
            for p in m["content"]
        )
    ]
    assert len(verify_messages) == 1
    verify_images = [p for p in verify_messages[0]["content"] if p["type"] == "image_url"]
    assert len(verify_images) == 3
