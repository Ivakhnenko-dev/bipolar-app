"""
Reference database of symptoms for self-monitoring, grouped by category.

Important: this is a self-tracking aid only. It does not diagnose any
condition. Patterns logged here are meant to be reviewed together with a
qualified mental health professional, not interpreted as a diagnosis by
the app itself.
"""

CATEGORY_MANIC = "manic_hypomanic"
CATEGORY_DEPRESSIVE = "depressive"
CATEGORY_MIXED = "mixed"
CATEGORY_ANXIETY = "anxiety"
CATEGORY_SLEEP = "sleep"
CATEGORY_COGNITIVE = "cognitive"
CATEGORY_PHYSICAL = "physical"
CATEGORY_OTHER = "other"

CATEGORY_LABELS = {
    CATEGORY_MANIC: "Маниакальные / гипоманиакальные",
    CATEGORY_DEPRESSIVE: "Депрессивные",
    CATEGORY_MIXED: "Смешанные состояния",
    CATEGORY_ANXIETY: "Тревожные",
    CATEGORY_SLEEP: "Сон",
    CATEGORY_COGNITIVE: "Когнитивные",
    CATEGORY_PHYSICAL: "Физические",
    CATEGORY_OTHER: "Прочее",
}

# (name, category, description)
SYMPTOM_SEED = [
    # Manic / hypomanic
    ("elevated_mood", CATEGORY_MANIC, "Приподнятое, чрезмерно позитивное настроение"),
    ("grandiosity", CATEGORY_MANIC, "Завышенная самооценка, ощущение особых способностей"),
    ("decreased_need_for_sleep", CATEGORY_MANIC, "Чувство бодрости при значительно меньшем сне"),
    ("talkativeness", CATEGORY_MANIC, "Повышенная разговорчивость, трудно остановиться"),
    ("racing_thoughts", CATEGORY_MANIC, "Скачка мыслей, ощущение что мысли обгоняют друг друга"),
    ("distractibility", CATEGORY_MANIC, "Внимание легко переключается на незначимые стимулы"),
    ("increased_goal_directed_activity", CATEGORY_MANIC, "Резкий рост активности — работа, проекты, соц. жизнь"),
    ("risky_behavior", CATEGORY_MANIC, "Импульсивные траты, рискованные решения без учёта последствий"),
    ("psychomotor_agitation", CATEGORY_MANIC, "Двигательное возбуждение, неусидчивость"),
    ("irritability_manic", CATEGORY_MANIC, "Раздражительность на фоне повышенной активности"),

    # Depressive
    ("depressed_mood", CATEGORY_DEPRESSIVE, "Устойчиво подавленное настроение, грусть, пустота"),
    ("anhedonia", CATEGORY_DEPRESSIVE, "Утрата интереса или удовольствия от привычных занятий"),
    ("fatigue", CATEGORY_DEPRESSIVE, "Постоянная усталость, упадок сил"),
    ("worthlessness_guilt", CATEGORY_DEPRESSIVE, "Чувство никчёмности или чрезмерной вины"),
    ("appetite_decrease", CATEGORY_DEPRESSIVE, "Снижение аппетита / потеря веса"),
    ("appetite_increase", CATEGORY_DEPRESSIVE, "Повышение аппетита / набор веса"),
    ("psychomotor_retardation", CATEGORY_DEPRESSIVE, "Заторможенность движений и речи"),
    ("suicidal_ideation", CATEGORY_DEPRESSIVE, "Мысли о смерти или самоповреждении"),
    ("social_withdrawal", CATEGORY_DEPRESSIVE, "Избегание общения, изоляция от близких"),
    ("hopelessness", CATEGORY_DEPRESSIVE, "Ощущение безнадёжности в отношении будущего"),

    # Mixed
    ("mixed_agitation_low_mood", CATEGORY_MIXED, "Возбуждение и энергия при одновременно сниженном настроении"),
    ("rapid_mood_shifts", CATEGORY_MIXED, "Быстрая смена настроения в течение дня"),
    ("emotional_lability", CATEGORY_MIXED, "Резкие перепады эмоций без явного повода"),

    # Anxiety
    ("anxiety_general", CATEGORY_ANXIETY, "Общая тревожность, беспокойство"),
    ("panic_symptoms", CATEGORY_ANXIETY, "Эпизоды паники — сердцебиение, одышка, страх"),
    ("intrusive_worry", CATEGORY_ANXIETY, "Навязчивые тревожные мысли"),
    ("restlessness", CATEGORY_ANXIETY, "Внутреннее беспокойство, невозможность расслабиться"),

    # Sleep
    ("insomnia", CATEGORY_SLEEP, "Трудности с засыпанием или поддержанием сна"),
    ("hypersomnia", CATEGORY_SLEEP, "Избыточная сонливость, длительный сон"),
    ("irregular_sleep_schedule", CATEGORY_SLEEP, "Нерегулярный график сна"),
    ("nightmares", CATEGORY_SLEEP, "Частые кошмары или тревожные сны"),

    # Cognitive
    ("concentration_issues", CATEGORY_COGNITIVE, "Трудности с концентрацией внимания"),
    ("memory_issues", CATEGORY_COGNITIVE, "Проблемы с кратковременной памятью"),
    ("indecisiveness", CATEGORY_COGNITIVE, "Трудности с принятием решений"),
    ("disorganized_thinking", CATEGORY_COGNITIVE, "Спутанность или хаотичность мышления"),

    # Physical
    ("headache", CATEGORY_PHYSICAL, "Головная боль"),
    ("appetite_physical_discomfort", CATEGORY_PHYSICAL, "Дискомфорт в теле, связанный с изменением аппетита"),
    ("libido_change", CATEGORY_PHYSICAL, "Изменение полового влечения"),
    ("psychomotor_tension", CATEGORY_PHYSICAL, "Мышечное напряжение"),

    # Other
    ("substance_use", CATEGORY_OTHER, "Употребление алкоголя/веществ вне обычного паттерна"),
    ("medication_missed", CATEGORY_OTHER, "Пропущенный приём назначенных препаратов"),
    ("stressful_event", CATEGORY_OTHER, "Значимое стрессовое событие в этот день"),
]


def seed_symptoms(db_session, Symptom):
    """Populate the symptoms table if empty. Idempotent — safe to call on every startup."""
    existing_names = {s.name for s in Symptom.query.all()}
    added = 0
    for name, category, description in SYMPTOM_SEED:
        if name not in existing_names:
            db_session.add(Symptom(name=name, category=category, description=description))
            added += 1
    if added:
        db_session.commit()
    return added
