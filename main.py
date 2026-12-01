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
    ui.dark_mode().enable()
    ui.colors(
        primary="#3b82f6",
        secondary="#8b5cf6",
        accent="#a855f7",
        dark="#090d1a",
    )

    ui.add_head_html("""
    <style>
      body {
        background:
          radial-gradient(circle at 12% 10%, rgba(139, 92, 246, 0.24), transparent 38%),
          radial-gradient(circle at 88% 12%, rgba(59, 130, 246, 0.22), transparent 42%),
          radial-gradient(circle at 50% 100%, rgba(124, 58, 237, 0.14), transparent 50%),
          #070b16;
        min-height: 100vh;
        color: #f1f5f9;
      }
      .glass-card {
        background: rgba(15, 23, 42, 0.62) !important;
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 18px;
        box-shadow: 0 12px 32px rgba(2, 6, 23, 0.45);
      }
      .glass-row {
        background: rgba(30, 41, 59, 0.42);
        border: 1px solid rgba(148, 163, 184, 0.12);
        border-radius: 12px;
      }
    </style>
    """)

    with ui.column().classes("w-full max-w-5xl mx-auto p-4 md:p-6 gap-5"):
        with ui.card().classes("glass-card w-full p-5"):
            ui.badge("ML + SQLITE FORECASTER", color="primary").props("outline").classes("mb-2")
            ui.label("Electricity Bill & Appliance Usage Forecaster").classes(
                "text-2xl md:text-3xl font-bold bg-gradient-to-r from-blue-400 via-indigo-300 to-purple-400 bg-clip-text text-transparent"
            )
            ui.label("Multiple Linear Regression + SQLite Tracker").classes("text-sm text-slate-300 mt-1")

        with ui.card().classes("glass-card w-full p-5"):
            ui.label("1. Maglagay ng Appliance Usage Hours").classes("text-lg font-semibold text-blue-300 mb-3")
            with ui.grid(columns=2).classes("w-full gap-3"):
                log_date = ui.input("Date (YYYY-MM-DD)", value=str(date.today())).props("outlined dark").classes("w-full")
                budget_limit = ui.number("Target Budget Cap (PHP)", value=700.0, min=0).props("outlined dark").classes("w-full")
                fan_input = ui.number("Electric Fan Hours", value=10.0, min=0, step=0.5).props("outlined dark").classes("w-full")
                pc_input = ui.number("PC / Laptop Hours", value=6.0, min=0, step=0.5).props("outlined dark").classes("w-full")
                cooker_input = ui.number("Rice Cooker / Heater Hours", value=2.0, min=0, step=0.5).props("outlined dark").classes("w-full")
                other_input = ui.number("Lights / Charger / Other Hours", value=3.0, min=0, step=0.5).props("outlined dark").classes("w-full")

            with ui.column().classes("w-full mt-4 p-3 rounded-xl bg-slate-900/60 border border-purple-400/20 gap-1"):
                result_label = ui.label("Estimated Bill: PHP 0.00").classes("text-xl font-bold text-blue-300")
                budget_status = ui.label("").classes("text-sm font-medium text-slate-300")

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
                if cap > 0 and est > cap:
                    budget_status.set_text(f"Warning: Lampas ng PHP {est - cap:.2f} sa budget cap mo!")
                    budget_status.classes(replace="text-sm font-medium text-rose-400")
                else:
                    budget_status.set_text("Pasok sa target budget cap.")
                    budget_status.classes(replace="text-sm font-medium text-emerald-400")
                refresh_views()
                ui.notify("Na-save ang forecast log!", type="positive")

            ui.button("Predict & Save Log", on_click=handle_predict_and_save, color="primary").classes(
                "mt-3 px-5 py-2 rounded-xl font-semibold"
            )

        weights_card = ui.card().classes("glass-card w-full p-5")
        logs_card = ui.card().classes("glass-card w-full p-5")

        def refresh_views():
            weights_card.clear()
            with weights_card:
                m = load_model()
                w = m["weights"]
                ui.label("2. Learned Multiple Linear Regression Weights").classes("text-lg font-semibold text-purple-300 mb-1")
                ui.label(
                    f"Base (Intercept): PHP {m['intercept']:.2f} | "
                    f"Fan: +{w['fan_hours']:.2f}/hr | PC: +{w['pc_hours']:.2f}/hr | "
                    f"Cooker: +{w['cooker_hours']:.2f}/hr | Other: +{w['other_hours']:.2f}/hr "
                    f"(Trained rows: {m.get('samples_used', 0)})"
                ).classes("text-sm text-slate-200 leading-relaxed")

            logs_card.clear()
            with logs_card:
                ui.label("3. Saved Usage Logs (Ilagay ang Actual Bill para mag-Retrain)").classes(
                    "text-lg font-semibold text-blue-300 mb-3"
                )
                for row in get_all_logs():
                    with ui.row().classes("glass-row w-full items-center justify-between px-3 py-2.5 mb-2 gap-3 flex-wrap"):
                        ui.label(
                            f"#{row['id']} | {row['log_date']} | "
                            f"Fan:{row['fan_hours']}h PC:{row['pc_hours']}h Cooker:{row['cooker_hours']}h Other:{row['other_hours']}h | "
                            f"Pred: PHP {row['predicted_bill']:.2f}"
                        ).classes("text-sm text-slate-200")

                        with ui.row().classes("items-center gap-2"):
                            actual_box = ui.number(
                                placeholder="Actual PHP",
                                value=row["actual_bill"],
                                min=0,
                            ).props("outlined dense dark").classes("w-32")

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

                            ui.button("Save Actual", on_click=save_actual, color="secondary").props("dense")
                            ui.button("Delete", on_click=remove_row, color="negative").props("dense flat")

        refresh_views()


ui.run(
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
    reload=False,
)