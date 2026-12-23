"""M3 Öneri Servisi (T25).

Bu servis, kullanıcı tercihlerini (Preference) alarak:
1. Sert kısıt filtrelerini (T21) ``preference.hard_filter_criteria()`` üzerinden uygular.
2. Eşleşen araç yoksa çelişki analizi yaparak ConflictReport ve esnetme önerileri üretir.
3. Eşleşen araçlar varsa TAM katalog sınırları üzerinden ağırlıklı puanlama (T22) ile
   en yüksek puanlı ilk 5 aracı seçer.
4. Güçlü/zayıf yan etiketlerini ve şablon açıklamasını ekleyerek RecommendationResult döner.
5. Yıllık tahmini enerji maliyetini (T40 / FR-11) ``app.cost.calculator`` ile hesaplar.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from app.config import get_settings
from app.cost.calculator import annual_cost_for_vehicle
from app.cost.defaults import DEFAULT_ANNUAL_KM, DEFAULT_ENERGY_PRICES
from app.engine.filters import evaluate_hard_filters
from app.engine.scoring import compute_catalogue_bounds, score_and_rank_vehicles
from app.schemas.preference import Preference
from app.schemas.recommendation import (
    ConflictReport,
    MatchedVehicleSummary,
    RecommendationItem,
    RecommendationResult,
    RelaxationSuggestion,
    ScoreBreakdown,
)
from app.schemas.vehicle import Vehicle


# ==============================================================================
# 1. Araç Verisini Yükleme (data/vehicles.csv — T04 gelince DB kullanılacak)
# ==============================================================================


def load_catalog_vehicles(csv_path: Optional[Path] = None) -> List[Vehicle]:
    """Katalogdaki gerçek araçları ``data/vehicles.csv`` dosyasından yükler.

    Üretim kodu ``tests/`` klasörüne bağımlı değildir; yol ``Settings.vehicles_csv_path``
    üzerinden okunur. Her satır ``Vehicle`` şeması ile doğrulanır.
    """
    path = csv_path or get_settings().vehicles_csv_path
    if not path.exists():
        return []

    vehicles: List[Vehicle] = []
    with open(path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            vehicles.append(Vehicle.model_validate(row))
    return vehicles


def _get_attr(vehicle: Any, field: str) -> Any:
    """Sözlük veya nesne (Vehicle) üzerinden güvenli alan okur."""
    if isinstance(vehicle, dict):
        return vehicle.get(field)
    return getattr(vehicle, field)


def _to_optional_float(value: Any) -> Optional[float]:
    """Sayısal tüketim verilerini doğrular; eksik veya geçersizse None döner."""
    if value is None or value == "":
        return None
    try:
        val = float(value)
        return val if val > 0 else None
    except (ValueError, TypeError):
        return None


# ==============================================================================
# 2. Güçlü ve Zayıf Yönleri Belirleme (Deterministik Kural Tabanlı, TR/EN)
# ==============================================================================


def _extract_strengths_and_weaknesses(
    vehicle: Any,
    sub_scores: Dict[str, Optional[float]],
    language: str = "tr",
    weights: Optional[Dict[str, int]] = None,
) -> Tuple[List[str], List[str]]:
    """Bir aracın alt puanlarına göre güçlü ve zayıf yön etiketlerini üretir.

    Ağırlığı 0 ("Önemsiz") olan kriterler etiketlerde yer almaz; tüm ağırlıklar
    0 ise eşit ağırlık kuralı gereği tüm kriterler aktif kabul edilir.
    """
    is_en = language == "en"
    all_zero = bool(weights) and all(w == 0 for w in weights.values())

    def _active(criterion: str) -> bool:
        return weights is None or all_zero or weights.get(criterion, 2) > 0

    strengths: List[str] = []
    weaknesses: List[str] = []

    fuel_score = sub_scores.get("fuel_economy")
    if _active("fuel_economy") and fuel_score is not None:
        if fuel_score >= 80.0:
            strengths.append(
                "High fuel/energy efficiency" if is_en else "Yüksek yakıt/enerji verimliliği"
            )
        elif fuel_score <= 40.0:
            weaknesses.append(
                "High fuel consumption for its class"
                if is_en
                else "Sınıfına göre yüksek yakıt tüketimi"
            )

    budget_score = sub_scores.get("budget_fit")
    if _active("budget_fit") and budget_score is not None:
        if budget_score >= 80.0:
            strengths.append(
                "High price advantage within budget"
                if is_en
                else "Bütçeye göre yüksek fiyat avantajı"
            )
        elif budget_score <= 35.0:
            weaknesses.append(
                "Price close to budget limit" if is_en else "Bütçe sınırına yakın fiyat"
            )

    space_score = sub_scores.get("interior_space")
    if _active("interior_space") and space_score is not None:
        if space_score >= 80.0:
            strengths.append(
                "Spacious boot and passenger room" if is_en else "Geniş bagaj ve yaşam alanı"
            )
        elif space_score <= 40.0:
            weaknesses.append("Limited boot capacity" if is_en else "Sınırlı bagaj hacmi")

    perf_score = sub_scores.get("performance")
    if _active("performance") and perf_score is not None:
        if perf_score >= 80.0:
            strengths.append("Strong engine performance" if is_en else "Güçlü motor performansı")
        elif perf_score <= 40.0:
            weaknesses.append("Low engine power" if is_en else "Düşük motor gücü")

    safety_score = sub_scores.get("safety")
    if _active("safety") and safety_score is not None:
        if safety_score >= 90.0:
            strengths.append(
                "5-star Euro NCAP safety rating"
                if is_en
                else "5 yıldızlı Euro NCAP güvenlik derecesi"
            )
        elif safety_score <= 60.0:
            weaknesses.append("Moderate safety score" if is_en else "Orta seviye güvenlik skoru")

    if not strengths:
        strengths.append("Balanced overall features" if is_en else "Dengeli genel özellikler")

    return strengths, weaknesses


def _generate_template_explanation(
    brand: str,
    model: str,
    strengths: List[str],
    language: str = "tr",
) -> str:
    """Yapay zeka kapalıyken dönecek şablon açıklama metni (TR/EN)."""
    strength_text = ", ".join(strengths[:2]).lower()
    if language == "en":
        return f"{brand} {model} is the most balanced option matching your criteria, especially with its {strength_text}."
    return f"{brand} {model}, özellikle {strength_text} ile belirlediğiniz kriterlere en uygun dengeli seçenektir."


# ==============================================================================
# 3. Çelişki ve Gevşetme Analizi (Hiç Araç Bulunamadığında)
# ==============================================================================


def _build_conflict_report(
    vehicles: Sequence[Any],
    criteria: Dict[str, Any],
    eliminated_counts: Dict[str, int],
    language: str = "tr",
) -> ConflictReport:
    """Kriterlere uyan araç çıkmadığında detaylı çelişki raporu oluşturur."""
    is_en = language == "en"
    conflicting_keys = [k for k, count in eliminated_counts.items() if count > 0]
    suggestions: List[RelaxationSuggestion] = []

    # 1. Bütçe esnetme önerisi: Diğer kısıtları sağlayan en ucuz araca göre bütçe öner
    budget_max = criteria.get("budget_max")
    if budget_max:
        without_budget = dict(criteria, budget_max=None)
        candidates_without_budget, _ = evaluate_hard_filters(vehicles, without_budget)
        if candidates_without_budget:
            cheapest = min(
                candidates_without_budget,
                key=lambda x: int(_get_attr(x, "price_try")),
            )
            cheapest_price = int(_get_attr(cheapest, "price_try"))
            if cheapest_price > budget_max:
                unlocked_count = len(
                    [
                        c
                        for c in candidates_without_budget
                        if int(_get_attr(c, "price_try")) <= cheapest_price
                    ]
                )
                cheapest_price_tr = f"{cheapest_price:,}".replace(",", ".")
                msg = (
                    f"Increasing your budget to {cheapest_price:,} TL unlocks {unlocked_count} new vehicle option(s)."
                    if is_en
                    else f"Bütçenizi {cheapest_price_tr} TL seviyesine çıkarırsanız {unlocked_count} yeni araç seçeneği açılacaktır."
                )
                suggestions.append(
                    RelaxationSuggestion(
                        constraint="budget_max",
                        current_value=budget_max,
                        suggested_value=cheapest_price,
                        message=msg,
                        additional_matches_unlocked=unlocked_count,
                    )
                )

    # 1b. Minimum bütçe esnetme önerisi: aralığın altında kalan araçlar geri gelsin
    budget_min = criteria.get("budget_min")
    if budget_min:
        without_min = dict(criteria, budget_min=None)
        candidates_without_min, _ = evaluate_hard_filters(vehicles, without_min)
        if candidates_without_min:
            priciest_price = max(int(_get_attr(c, "price_try")) for c in candidates_without_min)
            if priciest_price < budget_min:
                unlocked_count = len(
                    [c for c in candidates_without_min if int(_get_attr(c, "price_try")) >= priciest_price]
                )
                priciest_price_tr = f"{priciest_price:,}".replace(",", ".")
                msg = (
                    f"Lowering your minimum budget to {priciest_price:,} TL unlocks {unlocked_count} vehicle option(s)."
                    if is_en
                    else f"Minimum bütçenizi {priciest_price_tr} TL seviyesine düşürürseniz {unlocked_count} araç seçeneği açılacaktır."
                )
                suggestions.append(
                    RelaxationSuggestion(
                        constraint="budget_min",
                        current_value=budget_min,
                        suggested_value=priciest_price,
                        message=msg,
                        additional_matches_unlocked=unlocked_count,
                    )
                )

    # 2. Yakıt türü esnetme önerisi
    fuel_types = criteria.get("fuel_types")
    if fuel_types:
        relaxed_criteria = dict(criteria, fuel_types=[])
        unlocked, _ = evaluate_hard_filters(vehicles, relaxed_criteria)
        if unlocked:
            msg = (
                f"Relaxing your fuel preference unlocks {len(unlocked)} new vehicle(s) within your budget."
                if is_en
                else f"Yakıt tercihinizi esnetirseniz {len(unlocked)} yeni araç bütçenize dahil olacaktır."
            )
            suggestions.append(
                RelaxationSuggestion(
                    constraint="fuel_types",
                    current_value=fuel_types,
                    suggested_value="any",
                    message=msg,
                    additional_matches_unlocked=len(unlocked),
                )
            )

    # 3. Vites tercihi esnetme önerisi
    transmission = criteria.get("transmission")
    if transmission and transmission != "any":
        relaxed_criteria = dict(criteria, transmission=None)
        unlocked, _ = evaluate_hard_filters(vehicles, relaxed_criteria)
        if unlocked:
            msg = (
                f"Setting transmission to 'Any' unlocks {len(unlocked)} new vehicle(s)."
                if is_en
                else f"Vites tercihini 'Farketmez' olarak esnetirseniz {len(unlocked)} yeni araç açılacaktır."
            )
            suggestions.append(
                RelaxationSuggestion(
                    constraint="transmission",
                    current_value=transmission,
                    suggested_value="any",
                    message=msg,
                    additional_matches_unlocked=len(unlocked),
                )
            )

    # 4. Kasa tipi esnetme önerisi
    body_types = criteria.get("body_types")
    if body_types:
        relaxed_criteria = dict(criteria, body_types=[])
        unlocked, _ = evaluate_hard_filters(vehicles, relaxed_criteria)
        if unlocked:
            msg = (
                f"Considering other body types unlocks {len(unlocked)} new vehicle option(s)."
                if is_en
                else f"Farklı kasa tiplerini de değerlendirirseniz {len(unlocked)} yeni araç seçeneği bulunabilir."
            )
            suggestions.append(
                RelaxationSuggestion(
                    constraint="body_types",
                    current_value=body_types,
                    suggested_value="any",
                    message=msg,
                    additional_matches_unlocked=len(unlocked),
                )
            )

    # 5. Koltuk sayısı esnetme önerisi
    seats_min = criteria.get("seats_min")
    if seats_min and seats_min > 2:
        relaxed_criteria = dict(criteria, seats_min=None)
        unlocked, _ = evaluate_hard_filters(vehicles, relaxed_criteria)
        if unlocked:
            max_available_seats = max(int(_get_attr(v, "seats")) for v in unlocked)
            msg = (
                f"Lowering minimum seats to {max_available_seats} unlocks {len(unlocked)} new vehicle option(s)."
                if is_en
                else f"Minimum koltuk sayısını {max_available_seats} olarak esnetirseniz {len(unlocked)} yeni araç seçeneği açılacaktır."
            )
            suggestions.append(
                RelaxationSuggestion(
                    constraint="seats_min",
                    current_value=seats_min,
                    suggested_value=max_available_seats,
                    message=msg,
                    additional_matches_unlocked=len(unlocked),
                )
            )

    reason = (
        "No vehicles matched the specified hard constraints (budget, transmission, fuel, seats, or body type)."
        if is_en
        else "Belirttiğiniz sert kısıtlara (bütçe, vites, yakıt, koltuk veya kasa) uyan hiçbir araç bulunamadı."
    )
    explanation = (
        "The combination of criteria selected eliminates all available market options. "
        "You can consider the relaxation suggestions above."
        if is_en
        else (
            "Seçtiğiniz kriter kombinasyonu mevcut pazar seçeneklerini tamamen daraltmaktadır. "
            "Yukarıdaki esnetme önerilerini değerlendirebilirsiniz."
        )
    )

    return ConflictReport(
        status="conflict",
        has_conflict=True,
        reason=reason,
        conflicting_constraints=conflicting_keys,
        suggestions=suggestions,
        explanation=explanation,
    )


# ==============================================================================
# 4. Ana Öneri Üretim Fonksiyonu
# ==============================================================================


def _calculate_energy_costs(
    fuel_type: str,
    annual_km: int,
    cons_l: Optional[float],
    cons_kwh: Optional[float],
) -> Tuple[Optional[float], Optional[float]]:
    """Returns (estimated_annual_cost_try, cost_per_100km_try); None on missing/invalid data."""
    try:
        annual_cost = annual_cost_for_vehicle(
            fuel_type,
            annual_km,
            cons_l,
            cons_kwh,
            DEFAULT_ENERGY_PRICES,
        )
        per_100km = annual_cost_for_vehicle(
            fuel_type,
            100,
            cons_l,
            cons_kwh,
            DEFAULT_ENERGY_PRICES,
        )
    except ValueError:
        return None, None
    return (
        round(annual_cost, 2) if annual_cost is not None else None,
        round(per_100km, 2) if per_100km is not None else None,
    )


def generate_recommendations(
    preference: Union[Preference, Dict[str, Any]],
    vehicles: Optional[Sequence[Any]] = None,
) -> Union[RecommendationResult, ConflictReport]:
    """Kullanıcı tercihlerini değerlendirerek ilk 5 öneriyi veya çelişki raporunu döner.

    Parametreler:
    - preference: Doğrulanmış ``Preference`` nesnesi (sözlük verilirse doğrulanır).
    - vehicles: Test için opsiyonel araç havuzu (verilmezse ``data/vehicles.csv``'den yüklenir).
    """
    pref = (
        preference if isinstance(preference, Preference) else Preference.model_validate(preference)
    )
    candidate_pool: Sequence[Any] = vehicles if vehicles is not None else load_catalog_vehicles()
    lang = getattr(pref, "language", "tr") or "tr"

    # 1. Sert kısıt filtrelerini Preference.hard_filter_criteria() ile uygula
    criteria = pref.hard_filter_criteria()
    filtered_vehicles, eliminated = evaluate_hard_filters(candidate_pool, criteria)

    # 2. Hiç araç kalmadıysa -> Çelişki raporu (ConflictReport)
    if not filtered_vehicles:
        return _build_conflict_report(candidate_pool, criteria, eliminated, language=lang)

    # 3. Öncelik ağırlıklarını ScoringPriorities.weights() üzerinden al (low=1, medium=2, high=3)
    weights = pref.priorities.weights()

    # 4. Ağırlıklı puanlama ve sıralama (T22) — sınırlar TAM katalogdan hesaplanır;
    # bütçe uyumu (budget_fit) üst sınırı, bütçe sınırındaki araç 0 yerine 50 alacak
    # şekilde min(p_max, 2 * budget_max_try - p_min) ile ölçeklenir.
    catalogue_bounds = compute_catalogue_bounds(candidate_pool)
    scoring_bounds = dict(catalogue_bounds)
    if pref.budget_max_try is not None:
        p_min, p_max = scoring_bounds["price"]
        effective_p_max = min(p_max, 2.0 * float(pref.budget_max_try) - p_min)
        effective_p_min = min(p_min, effective_p_max)
        scoring_bounds["price"] = (effective_p_min, effective_p_max)

    ranked_results = score_and_rank_vehicles(
        filtered_vehicles,
        weights=weights,
        custom_bounds=scoring_bounds,
    )

    # 5. Tüm uygun araçları (all_matches) ve model çeşitlilikli ilk 5 öneriyi oluştur
    raw_annual_km = getattr(pref, "annual_km", None)
    annual_km = DEFAULT_ANNUAL_KM if raw_annual_km is None else raw_annual_km
    all_zero_weights = bool(weights) and all(w == 0 for w in weights.values())

    all_matches: List[MatchedVehicleSummary] = []
    top_5_items: List[RecommendationItem] = []
    seen_models: set[Tuple[str, str]] = set()

    for item in ranked_results:
        v = item["vehicle"]
        sub_scores = item["sub_scores"]
        active_criteria = [c for c in sub_scores if all_zero_weights or weights.get(c, 2) > 0]
        if not active_criteria:
            active_criteria = list(sub_scores)
        total_criteria = len(active_criteria)
        scored_count = sum(1 for c in active_criteria if sub_scores.get(c) is not None)

        brand = str(_get_attr(v, "brand"))
        model = str(_get_attr(v, "model"))
        variant = str(_get_attr(v, "variant"))
        year = int(_get_attr(v, "year"))
        price = int(_get_attr(v, "price_try"))
        body_type = str(_get_attr(v, "body_type"))
        fuel_type = str(_get_attr(v, "fuel_type"))
        trans = str(_get_attr(v, "transmission"))
        v_id = int(_get_attr(v, "id"))
        raw_hp = _get_attr(v, "power_hp")
        power_hp = int(raw_hp) if raw_hp not in (None, "") else None

        # Yıllık ve 100 km enerji maliyeti hesabı (T40 / FR-11)
        cons_l = _to_optional_float(_get_attr(v, "consumption_l_100km"))
        cons_kwh = _to_optional_float(_get_attr(v, "consumption_kwh_100km"))
        estimated_cost, cost_per_100km = _calculate_energy_costs(
            fuel_type,
            annual_km,
            cons_l,
            cons_kwh,
        )

        all_matches.append(
            MatchedVehicleSummary(
                rank=item["rank"],
                vehicle_id=v_id,
                brand=brand,
                model=model,
                variant=variant,
                year=year,
                price_try=price,
                body_type=body_type,
                fuel_type=fuel_type,
                transmission=trans,
                power_hp=power_hp,
                score=item["score"],
                scored_criteria_count=scored_count,
                total_criteria_count=total_criteria,
                cost_per_100km_try=cost_per_100km,
                estimated_annual_cost_try=estimated_cost,
            )
        )

        model_key = (brand.strip().lower(), model.strip().lower())
        if len(top_5_items) < 5 and model_key not in seen_models:
            seen_models.add(model_key)
            strengths, weaknesses = _extract_strengths_and_weaknesses(
                v, sub_scores, language=lang, weights=weights
            )
            # NFR-04: Eksik veri 0.0 olarak gösterilmez; None olarak bırakılır
            breakdown = ScoreBreakdown(
                fuel_economy=sub_scores.get("fuel_economy"),
                interior_space=sub_scores.get("interior_space"),
                performance=sub_scores.get("performance"),
                budget_fit=sub_scores.get("budget_fit"),
                safety=sub_scores.get("safety"),
            )
            top_5_items.append(
                RecommendationItem(
                    rank=len(top_5_items) + 1,
                    vehicle_id=v_id,
                    brand=brand,
                    model=model,
                    variant=variant,
                    year=year,
                    price_try=price,
                    body_type=body_type,
                    fuel_type=fuel_type,
                    transmission=trans,
                    score=item["score"],
                    score_breakdown=breakdown,
                    strengths=strengths,
                    weaknesses=weaknesses,
                    explanation=_generate_template_explanation(
                        brand, model, strengths, language=lang
                    ),
                    estimated_annual_cost_try=estimated_cost,
                    scored_criteria_count=scored_count,
                    total_criteria_count=total_criteria,
                    cost_per_100km_try=cost_per_100km,
                )
            )

    applied_filters = {k: v for k, v in criteria.items() if v is not None and v != []}

    return RecommendationResult(
        status="success",
        total_matches=len(filtered_vehicles),
        recommendations=top_5_items,
        all_matches=all_matches,
        applied_filters=applied_filters,
        weights_used=weights,
    )
