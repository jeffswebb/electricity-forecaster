from datetime import date
import os
from nicegui import ui
from db import add_log, delete_log, get_all_logs, get_training_rows, init_db, update_actual_bill
from model import load_model, predict_bill, train_model


def seed_initial_data():
    if get_all_logs():
        return
    samples = [
        ("2026-10-05", 10.0, 6.0, 2.0, 3.0, 565.0),
        ("2026-10-12", 12.0, 8.0, 3.0, 4.0, 690.0),
        ("2026-10-19", 9.0, 5.0, 2.0, 2.5, 505.0),
        ("2026-10-26", 14.0, 9.0, 4.0, 4.0, 810.0),
        ("2026-11-02", 11.0, 7.0, 2.5, 3.0, 625.0),
        ("2026-11-09", 13.0, 8.5, 3.5, 3.5, 750.0),
        ("2026-11-16", 10.5, 6.5, 2.0, 3.0, 585.0),
        ("2026-11-23", 15.0, 10.0, 4.0, 4.5, 875.0),
    ]
    for d, fan, pc, cooker, other, actual in samples:
        pred = predict_bill(fan, pc, cooker, other)
        add_log(d, fan, pc, cooker, other, pred, actual)
    train_model(get_training_rows())


init_db()
seed_initial_data()


@ui.page("/")
def index():
    ui.dark_mode().disable()
    ui.colors(
        primary="#ec4899",
        secondary="#f472b6",
        accent="#db2777",
        dark="#1f121b",
    )

    ui.add_head_html("""
    <style>
      @keyframes floatPink {
        0%, 100% { transform: translate(0px, 0px) scale(1); opacity: 0.55; }
        50% { transform: translate(18px, -14px) scale(1.1); opacity: 0.8; }
      }
      @keyframes floatRose {
        0%, 100% { transform: translate(0px, 0px) scale(1); opacity: 0.45; }
        50% { transform: translate(-16px, 16px) scale(1.12); opacity: 0.72; }
      }
      body {
        background:
          radial-gradient(circle at 10% 10%, rgba(244, 114, 182, 0.24), transparent 40%),
          radial-gradient(circle at 90% 12%, rgba(251, 207, 232, 0.55), transparent 42%),
          linear-gradient(160deg, #fff8fb 0%, #fdf2f8 48%, #ffffff 100%) !important;
        min-height: 100vh;
        color: #27131e;
        overflow-x: hidden;
      }
      .pink-orb-1 {
        position: fixed;
        top: -90px;
        left: -90px;
        width: 360px;
        height: 360px;
        border-radius: 9999px;
        background: radial-gradient(circle, rgba(236, 72, 153, 0.25), transparent 70%);
        filter: blur(36px);
        pointer-events: none;
        z-index: 0;
        animation: floatPink 9s ease-in-out infinite;
      }
      .pink-orb-2 {
        position: fixed;
        bottom: -100px;
        right: -90px;
        width: 400px;
        height: 400px;
        border-radius: 9999px;
        background: radial-gradient(circle, rgba(249, 168, 212, 0.36), transparent 70%);
        filter: blur(42px);
        pointer-events: none;
        z-index: 0;
        animation: floatRose 11s ease-in-out infinite;
      }
      .page-layer {
        position: relative;
        z-index: 1;
      }
      .cream-glass {
        background: rgba(255, 255, 255, 0.86) !important;
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1.5px solid rgba(244, 114, 182, 0.28);
        border-radius: 24px;
        box-shadow: 0 14px 36px rgba(219, 39, 119, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.95);
      }
      .pink-pop-btn {
        background: linear-gradient(135deg, #ec4899 0%, #f43f5e 100%) !important;
        color: #ffffff !important;
        border-radius: 16px !important;
        box-shadow: 0 10px 24px rgba(236, 72, 153, 0.32);
      }
      .pink-log-card {
        background: linear-gradient(90deg, rgba(252, 231, 243, 0.65) 0%, rgba(255, 255, 255, 0.92) 100%);
        border: 1px solid rgba(244, 114, 182, 0.26);
        border-left: 5px solid #ec4899;
        border-radius: 16px;
      }
    </style>
    <div class="pink-orb-1"></div>
    <div class="pink-orb-2"></div>
    """)

    with ui.column().classes("page-layer w-full max-w-2xl mx-auto p-4 md:p-6 gap-5"):
        # Single-Column Hero Banner
        with ui.card().classes("cream-glass w-full p-6"):
            ui.badge("PINK & WHITE STUDIO • MLR + SQLITE", color="pink").props("outline").classes(
                "px-3 py-1 font-semibold mb-2"
            )
            ui.label("Electricity Bill & Appliance Usage Forecaster").classes(
                "text-2xl md:text-3xl font-extrabold "
                "bg-gradient-to-r from-pink-600 via-rose-500 to-fuchsia-500 bg-clip-text text-transparent"
            )
            ui.label("Single-column smart estimator with budget cap alerts & model retraining.").classes(
                "text-sm text-rose-900/75 mt-1 font-medium"
            )

        # Single-Column Appliance Inputs
        with ui.card().classes("cream-glass w-full p-6"):
            ui.label("01 / APPLIANCE INPUTS").classes("text-xs font-extrabold tracking-widest text-pink-500")
            ui.label("Maglagay ng Appliance Usage Hours").classes("text-xl font-bold text-rose-950 mb-3")

            with ui.column().classes("w-full gap-3"):
                log_date = ui.input("Date (YYYY-MM-DD)", value=str(date.today())).props("outlined rounded").classes(
                    "w-full bg-white/85"
                )
                budget_limit = ui.number("Target Budget Cap (PHP)", value=700.0, min=0).props("outlined rounded").classes(
                    "w-full bg-white/85"
                )
                fan_input = ui.number("Electric Fan Hours", value=10.0, min=0, step=0.5).props("outlined rounded").classes(
                    "w-full bg-white/85"
                )
                pc_input = ui.number("PC / Laptop Hours", value=6.0, min=0, step=0.5).props("outlined rounded").classes(
                    "w-full bg-white/85"
                )
                cooker_input = ui.number("Rice Cooker / Heater Hours", value=2.0, min=0, step=0.5).props(
                    "outlined rounded"
                ).classes("w-full bg-white/85")
                other_input = ui.number("Lights / Charger / Other Hours", value=3.0, min=0, step=0.5).props(
                    "outlined rounded"
                ).classes("w-full bg-white/85")

            # Single-Column Forecast Box + Budget Meter
            with ui.column().classes(
                "w-full mt-5 p-4 rounded-2xl bg-pink-50/90 border border-pink-200 gap-2"
            ):
                ui.label("LIVE ESTIMATE").classes("text-xs font-extrabold tracking-widest text-pink-600")
                result_label = ui.label("Estimated Bill: PHP 0.00").classes("text-2xl font-extrabold text-pink-700")
                budget_meter = ui.linear_progress(value=0.0, show_value=False).props(
                    "rounded size=10px color=pink track-color=pink-2"
                )
                budget_status = ui.label("I-click ang Predict & Save Log para makita ang budget status.").classes(
                    "text-sm font-medium text-rose-900/80"
                )

            def handle_predict_and_save():
                model_data = load_model()
                est = predict_bill(
                    fan_input.value or 0,
                    pc_input.value or 0,
                    cooker_input.value or 0,
                    other_input.value or 0,
                    model_data,
                )
                add_log(
                    log_date.value or str(date.today()),
                    float(fan_input.value or 0),
                    float(pc_input.value or 0),
                    float(cooker_input.value or 0),
                    float(other_input.value or 0),
                    est,
                    actual_bill=None,
                )
                result_label.set_text(f"Estimated Bill: PHP {est:.2f}")
                cap = float(budget_limit.value or 0)

                if cap > 0:
                    ratio = min(max(est / cap, 0.0), 1.0)
                    budget_meter.set_value(ratio)
                    if est > cap:
                        budget_meter.props(remove="color=pink", add="color=negative")
                        budget_status.set_text(f"Lampas ng PHP {est - cap:.2f} sa budget cap mo!")
                        budget_status.classes(replace="text-sm font-bold text-rose-600")
                    else:
                        budget_meter.props(remove="color=negative", add="color=pink")
                        budget_status.set_text(f"Pasok sa target budget cap (PHP {cap - est:.2f} natitira).")
                        budget_status.classes(replace="text-sm font-bold text-pink-700")
                else:
                    budget_meter.set_value(0.5)
                    budget_status.set_text("Walang naka-set na budget cap.")
                    budget_status.classes(replace="text-sm font-medium text-rose-900/80")

                refresh_views()
                ui.notify("Na-save ang forecast log!", type="positive")

            ui.button("Predict & Save Log", on_click=handle_predict_and_save).classes(
                "pink-pop-btn w-full mt-4 py-2.5 font-bold"
            )

        weights_card = ui.card().classes("cream-glass w-full p-6")
        logs_card = ui.card().classes("cream-glass w-full p-6")

        def refresh_views():
            weights_card.clear()
            with weights_card:
                m = load_model()
                w = m["weights"]
                ui.label("02 / MODEL WEIGHTS").classes("text-xs font-extrabold tracking-widest text-pink-500")
                ui.label("Learned Multiple Linear Regression Weights").classes("text-xl font-bold text-rose-950 mb-2")

                with ui.column().classes("w-full p-3.5 rounded-2xl bg-pink-50/85 border border-pink-200/80 gap-1"):
                    ui.label(f"Base Intercept: PHP {m['intercept']:.2f} ({m.get('samples_used', 0)} trained rows)").classes(
                        "text-sm font-bold text-rose-950"
                    )
                    ui.label(
                        f"Fan: +{w['fan_hours']:.2f}/hr • PC: +{w['pc_hours']:.2f}/hr • "
                        f"Cooker: +{w['cooker_hours']:.2f}/hr • Other: +{w['other_hours']:.2f}/hr"
                    ).classes("text-xs font-semibold text-pink-700")

            logs_card.clear()
            with logs_card:
                ui.label("03 / USAGE LOGS & RETRAINING").classes("text-xs font-extrabold tracking-widest text-pink-500")
                ui.label("Saved Usage Logs (Ilagay ang Actual Bill para mag-Retrain)").classes(
                    "text-xl font-bold text-rose-950 mb-3"
                )
                for row in get_all_logs():
                    with ui.column().classes("pink-log-card w-full p-3.5 mb-2.5 gap-2"):
                        ui.label(
                            f"#{row['id']} • {row['log_date']} • Pred: PHP {row['predicted_bill']:.2f}"
                        ).classes("text-sm font-bold text-rose-950")
                        ui.label(
                            f"Fan: {row['fan_hours']}h | PC: {row['pc_hours']}h | "
                            f"Cooker: {row['cooker_hours']}h | Other: {row['other_hours']}h"
                        ).classes("text-xs font-medium text-rose-900/80")

                        with ui.row().classes("w-full items-center gap-2"):
                            actual_box = ui.number(
                                placeholder="Actual PHP",
                                value=row["actual_bill"],
                                min=0,
                            ).props("outlined dense").classes("flex-1 bg-white")

                            def save_actual(r_id=row["id"], box=actual_box):
                                if box.value is None:
                                    ui.notify("Maglagay muna ng actual bill.", type="warning")
                                    return
                                update_actual_bill(r_id, float(box.value))
                                train_model(get_training_rows())
                                refresh_views()
                                ui.notify(f"Updated Log #{r_id} at na-retrain ang model!", type="positive")

                            def remove_row(r_id=row["id"]):
                                delete_log(r_id)
                                train_model(get_training_rows())
                                refresh_views()
                                ui.notify(f"Deleted Log #{r_id}", type="info")

                            ui.button("Save Actual", on_click=save_actual, color="pink").props("dense unelevated")
                            ui.button("Delete", on_click=remove_row, color="negative").props("dense flat")

        refresh_views()


ui.run(
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
    reload=False,
)