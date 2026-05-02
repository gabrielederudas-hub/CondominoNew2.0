import streamlit as st
import pandas as pd
import json
import os
import plotly.express as px

# --- GESTIONE DATI (JSON) ---
class CondoData:
    def __init__(self):
        self.file_path = "condominio_db.json"
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as f:
                    return json.load(f)
            except:
                pass
        return {
            "preventivo": {"A": 1000.0, "B": 500.0, "D": 2000.0},
            "unita": [
                {"ID": "Appartamento 1", "A": 500.0, "B": 500.0, "D": 500.0},
                {"ID": "Appartamento 2", "A": 500.0, "B": 500.0, "D": 500.0}
            ]
        }

    def save(self):
        with open(self.file_path, "w") as f:
            json.dump(self.data, f, indent=4)

# --- FUNZIONE DI CALCOLO ---
def calcola_quota(spesa_annua, millesimi_unita, millesimi_totali):
    if millesimi_totali <= 0: return 0.0
    # (Spesa / 12 mesi) * (millesimi_alloggio / millesimi_totali_reali)
    return round((spesa_annua / 12) * (millesimi_unita / millesimi_totali), 2)

def main():
    st.set_page_config(page_title="Condominio PRO", layout="wide")
    db = CondoData()
    
    # Header stile App
    st.title("🏢 Gestione Condominio")
    st.markdown("---")

    tab1, tab2, tab3 = st.tabs(["📊 Riepilogo Rate", "💰 Bilancio Spese", "👥 Anagrafica Millesimi"])

    # --- TAB 1: DASHBOARD ---
    with tab1:
        df_u = pd.DataFrame(db.data["unita"])
        p = db.data["preventivo"]
        
        # Somma millesimi reali per calcolo proporzionale
        m_tot = {k: df_u[k].sum() for k in ["A", "B", "D"]}
        
        report = []
        for _, row in df_u.iterrows():
            qa = calcola_quota(p["A"], row["A"], m_tot["A"])
            qb = calcola_quota(p["B"], row["B"], m_tot["B"])
            qd = calcola_quota(p["D"], row["D"], m_tot["D"])
            tot_m = qa + qb + qd
            report.append({
                "Unità": row["ID"],
                "Proprietà (A)": qa,
                "Scale (B)": qb,
                "Risc (D)": qd,
                "TOTALE MENSILE": tot_m,
                "Rata Annuale": round(tot_m * 12, 2)
            })
        
        df_rep = pd.DataFrame(report)
        
        # Metriche veloci
        c1, c2, c3 = st.columns(3)
        c1.metric("Budget Totale Annuo", f"€ {sum(p.values()):,.2f}")
        c2.metric("Numero Unità", len(df_u))
        c3.metric("Millesimi Totali (A)", f"{m_tot['A']:.1f}")

        st.subheader("Prospetto Rate Mensili")
        st.dataframe(df_rep, use_container_width=True, hide_index=True)
        
        fig = px.bar(df_rep, x="Unità", y="TOTALE MENSILE", color="Unità", title="Carico Mensile per Unità")
        st.plotly_chart(fig, use_container_width=True)

    # --- TAB 2: SPESE ---
    with tab2:
        st.subheader("Modifica Spese Annuali")
        with st.form("form_preventivo"):
            col_a, col_b, col_d = st.columns(3)
            new_a = col_a.number_input("Tabella A (Spese Generali)", value=float(p["A"]), step=50.0)
            new_b = col_b.number_input("Tabella B (Scale/Luce)", value=float(p["B"]), step=50.0)
            new_d = col_d.number_input("Tabella D (Riscaldamento)", value=float(p["D"]), step=50.0)
            
            if st.form_submit_button("💾 Salva Nuovo Preventivo"):
                db.data["preventivo"] = {"A": new_a, "B": new_b, "D": new_d}
                db.save()
                st.success("Bilancio aggiornato!")
                st.rerun()

    # --- TAB 3: UNITA ---
    with tab3:
        st.subheader("Anagrafica Unità e Millesimi")
        st.info("Puoi modificare i nomi e i millesimi direttamente nella tabella qui sotto. Usa 'Delete' per eliminare o l'ultima riga per aggiungere.")
        
        # L'editor magico di Streamlit
        edited_df = st.data_editor(
            df_u, 
            num_rows="dynamic", 
            use_container_width=True,
            column_config={
                "A": st.column_config.NumberColumn("Mill. Proprietà", min_value=0),
                "B": st.column_config.NumberColumn("Mill. Scale", min_value=0),
                "D": st.column_config.NumberColumn("Mill. Risc", min_value=0),
            }
        )
        
        # Validazione millesimi
        st.write("---")
        sum_a = edited_df["A"].sum()
        if abs(sum_a - 1000) > 0.1:
            st.warning(f"⚠️ La somma dei millesimi Proprietà è {sum_a}. Solitamente dovrebbe essere 1000.")
        else:
            st.success("✅ Somma millesimi corretta (1000).")

        if st.button("💾 Salva Anagrafica"):
            db.data["unita"] = edited_df.to_dict('records')
            db.save()
            st.success("Anagrafica salvata con successo!")
            st.rerun()

if __name__ == "__main__":
    main()
