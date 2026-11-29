from datetime import date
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
    with ui.column().classes("w-full max-w-4xl mx-auto p-4 gap-4"):
        ui.label("Electricity Bill & Appliance Usage Forecaster").classes("text-2xl font-bold")
        ui.label("Multiple Linear Regression + SQLite Tracker").classes("text-sm text-gray-500")

        with ui.card().classes("w-full p-4"):
            ui.label("1. Maglagay ng Appliance Usage Hours").classes("text-lg font-semibold mb-2")
            with ui.grid(columns=2).classes("w-full gap-3"):
                log_date = ui.input("Date (YYYY-MM-DD)", value=str(date.today())).classes("w-full")
                budget_limit = ui.number("Target Budget Cap (PHP)", value=700.0, min=0).classes("w-full")
                fan_input = ui.number("Electric Fan Hours", value=10.0, min=0, step=0.5).classes("w-full")
                pc_input = ui.number("PC / Laptop Hours", value=6.0, min=0, step=0.5).classes("w-full")
                cooker_input = ui.number("Rice Cooker / Heater Hours", value=2.0, min=0, step=0.5).classes("w-full")
                other_input = ui.number("Lights / Charger / Other Hours", value=3.0, min=0, step=0.5).classes("w-full")

            result_label = ui.label("Estimated Bill: PHP 0.00").classes("text-xl font-bold text-blue-600 mt-3")
            budget_status = ui.label("").classes("text-sm font-medium")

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
                    budget_status.classes(replace="text-sm font-medium text-red-600")
                else:
                    budget_status.set_text("Pasok sa target budget cap.")
                    budget_status.classes(replace="text-sm font-medium text-green-600")
                refresh_views()
                ui.notify("Na-save ang forecast log!", type="positive")

            ui.button("Predict & Save Log", on_click=handle_predict_and_save).classes("mt-2")

        weights_card = ui.card().classes("w-full p-4")
        logs_card = ui.card().classes("w-full p-4")

        def refresh_views():
            weights_card.clear()
            with weights_card:
                m = load_model()
                w = m["weights"]
                ui.label("2. Learned Multiple Linear Regression Weights").classes("text-lg font-semibold")
                ui.label(
                    f"Base (Intercept): PHP {m['intercept']:.2f} | "
                    f"Fan: +{w['fan_hours']:.2f}/hr | PC: +{w['pc_hours']:.2f}/hr | "
                    f"Cooker: +{w['cooker_hours']:.2f}/hr | Other: +{w['other_hours']:.2f}/hr "
                    f"(Trained rows: {m.get('samples_used', 0)})"
                ).classes("text-sm text-gray-700")

            logs_card.clear()
            with logs_card:
                ui.label("3. Saved Usage Logs (Ilagay ang Actual Bill para mag-Retrain)").classes("text-lg font-semibold mb-2")
                for row in get_all_logs():
                    with ui.row().classes("w-full items-center justify-between border-b py-2 gap-2"):
                        ui.label(
                            f"#{row['id']} | {row['log_date']} | "
                            f"Fan:{row['fan_hours']}h PC:{row['pc_hours']}h Cooker:{row['cooker_hours']}h Other:{row['other_hours']}h | "
                            f"Pred: PHP {row['predicted_bill']:.2f}"
                        ).classes("text-sm")

                        with ui.row().classes("items-center gap-2"):
                            actual_box = ui.number(
                                placeholder="Actual PHP",
                                value=row["actual_bill"],
                                min=0,
                            ).classes("w-32")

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

                            ui.button("Save Actual", on_click=save_actual).props("dense")
                            ui.button("Delete", on_click=remove_row, color="red").props("dense flat")

        refresh_views()


ui.run(host="0.0.0.0", port=8000, reload=False)