"""
Script per generare il template Word DVR con tag Jinja2/docxtpl.
Eseguire una volta per creare template_dvr_base.docx

Versione completa con:
- Planimetria
- Riepilogo asset
- Analisi interferenze
- Valutazione dettagliata rischi (Knowledge Graph)
- Riferimenti normativi
- Misure di prevenzione

Eseguire con: python create_docx_template.py
Il file verrà salvato nella directory corrente.
"""

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def create_dvr_template():
    doc = Document()

    # --- TITOLO E INTESTAZIONE ---
    heading = doc.add_heading('DOCUMENTO VALUTAZIONE RISCHI (DVR)', 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Sottotitolo dinamico
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('Progetto: {{ canvas.name }}')
    run.bold = True
    run.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('Data elaborazione: {{ generation_date }}')

    # Descrizione progetto
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('{{ canvas.description }}')

    doc.add_paragraph()

    # --- STATISTICHE RIEPILOGO ---
    doc.add_heading('Riepilogo Generale', level=1)

    stats_table = doc.add_table(rows=2, cols=4)
    stats_table.style = 'Table Grid'

    hdr = stats_table.rows[0].cells
    hdr[0].text = 'Totale Asset'
    hdr[1].text = 'Totale Interferenze'
    hdr[2].text = 'Alert Critici'
    hdr[3].text = 'Alert Alti'

    vals = stats_table.rows[1].cells
    vals[0].text = '{{ total_assets }}'
    vals[1].text = '{{ total_alerts }}'
    vals[2].text = '{{ critical_alerts }}'
    vals[3].text = '{{ high_alerts }}'

    doc.add_paragraph()

    # --- SEZIONE 1: PLANIMETRIA ---
    doc.add_heading('1. Planimetria e Analisi Visiva', level=1)
    doc.add_paragraph('Di seguito viene riportata la mappa dei rischi elaborata con evidenza delle zone '
                      'di influenza e delle interferenze rilevate tra le attrezzature:')

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run('{{ floor_plan_image }}')

    doc.add_page_break()

    # --- SEZIONE 2: RIEPILOGO ASSET ---
    doc.add_heading('2. Inventario Macchinari e Risorse', level=1)

    doc.add_paragraph('Totale asset presenti: {{ total_assets }}')
    doc.add_paragraph('')
    doc.add_paragraph('Tipi di attrezzature censite:')

    # RichText placeholder - {{r ...}} syntax per formattazione avanzata
    doc.add_paragraph('{{r asset_types_text }}')

    doc.add_paragraph()

    # --- SEZIONE 3: VALUTAZIONE RISCHI SPECIFICI PER ATTREZZATURA ---
    doc.add_heading('3. Valutazione Rischi Specifici per Attrezzatura', level=1)

    p_intro = doc.add_paragraph()
    p_intro.add_run('Analisi dei rischi intrinseci legati all\'utilizzo delle attrezzature, '
                    'indipendentemente dalla loro posizione. I rischi mostrati sono quelli '
                    'attivati dall\'utente nell\'Inspector di valutazione.')
    doc.add_paragraph('')

    # RichText placeholder per i dettagli degli asset con rischi attivi
    doc.add_paragraph('{{r assets_details_text }}')

    doc.add_page_break()

    # --- SEZIONE 4: INTERFERENZE RILEVATE ---
    doc.add_heading('4. Interferenze Rilevate', level=1)

    doc.add_paragraph('Sono state identificate le seguenti interferenze tra le attrezzature:')
    doc.add_paragraph('')
    doc.add_paragraph('Totale interferenze: {{ total_alerts }}')
    doc.add_paragraph('')
    # RichText placeholder con colori per livelli di rischio
    doc.add_paragraph('{{r alerts_text }}')

    doc.add_page_break()

    # --- SEZIONE 5: VALUTAZIONE DETTAGLIATA RISCHI (dal Knowledge Graph) ---
    doc.add_heading('5. Valutazione Dettagliata dei Rischi (Template)', level=1)

    p_intro = doc.add_paragraph()
    p_intro.add_run('La seguente sezione riporta la valutazione dettagliata di ciascun rischio '
                    'associato alle attrezzature presenti, con i relativi riferimenti normativi '
                    'e le misure di prevenzione e protezione da adottare.')
    doc.add_paragraph('')

    # Matrice rischio spiegazione
    p_matrix = doc.add_paragraph()
    p_matrix.add_run('Legenda Livelli di Rischio (R = P × D):').bold = True
    doc.add_paragraph('• CRITICAL (R ≥ 12): Rischio non accettabile, intervento immediato')
    doc.add_paragraph('• HIGH (R ≥ 8): Rischio elevato, intervento urgente')
    doc.add_paragraph('• MEDIUM (R ≥ 4): Rischio moderato, pianificare miglioramenti')
    doc.add_paragraph('• LOW (R < 4): Rischio accettabile, mantenere controlli')

    doc.add_paragraph('')
    doc.add_paragraph('')

    # RichText con la valutazione dettagliata di ogni rischio
    doc.add_paragraph('{{r risk_assessments_text }}')

    doc.add_page_break()

    # --- SEZIONE 6: RIFERIMENTI NORMATIVI ---
    doc.add_heading('6. Riferimenti Normativi Applicabili', level=1)

    doc.add_paragraph('Le seguenti normative sono state considerate nella valutazione dei rischi:')
    doc.add_paragraph('')
    doc.add_paragraph('{{r legal_references_text }}')

    doc.add_paragraph()

    # --- SEZIONE 7: RIEPILOGO MISURE DI PREVENZIONE ---
    doc.add_heading('7. Riepilogo Misure di Prevenzione e Protezione', level=1)

    doc.add_paragraph('Di seguito si riporta l\'elenco completo delle misure di prevenzione '
                      'e protezione da adottare, raggruppate per tipologia. Le misure contrassegnate '
                      'con ★ sono obbligatorie per legge.')
    doc.add_paragraph('')

    # RichText con tutte le misure raggruppate per tipo
    doc.add_paragraph('{{r all_measures_text }}')

    doc.add_page_break()

    # --- SEZIONE 8: DICHIARAZIONI FINALI ---
    doc.add_heading('8. Dichiarazioni e Responsabilità', level=1)

    doc.add_paragraph('Il presente documento costituisce parte integrante del Documento di '
                      'Valutazione dei Rischi aziendale ai sensi del D.Lgs. 81/08 e s.m.i.')
    doc.add_paragraph('')
    doc.add_paragraph('Il datore di lavoro dichiara di:')
    doc.add_paragraph('• Aver effettuato la valutazione dei rischi considerando tutti i fattori pertinenti')
    doc.add_paragraph('• Aver individuato le misure di prevenzione e protezione necessarie')
    doc.add_paragraph('• Aver programmato le azioni di miglioramento')
    doc.add_paragraph('• Aver informato i lavoratori sui rischi e sulle misure di prevenzione')

    doc.add_paragraph('')
    doc.add_paragraph('')

    # Firma
    p_sign = doc.add_paragraph()
    p_sign.add_run('Data: _____________________     Firma Datore di Lavoro: _____________________')

    doc.add_paragraph('')
    p_sign2 = doc.add_paragraph()
    p_sign2.add_run('Firma RSPP: _____________________     Firma RLS: _____________________')

    # --- CHIUSURA ---
    doc.add_paragraph()
    doc.add_paragraph()
    p_footer = doc.add_paragraph()
    p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_footer = p_footer.add_run('Documento generato automaticamente da Visual DVR System - SafetyTwin')
    run_footer.italic = True
    run_footer.font.size = Pt(10)

    filename = 'template_dvr_base.docx'
    doc.save(filename)
    print(f"Template generato con successo: {filename}")
    print(f"Percorso: {filename}")
    print("\nSezioni incluse:")
    print("  1. Planimetria e Analisi Visiva")
    print("  2. Inventario Macchinari e Risorse")
    print("  3. Valutazione Rischi Specifici per Attrezzatura (NEW - per-asset active risks)")
    print("  4. Interferenze Rilevate")
    print("  5. Valutazione Dettagliata dei Rischi (Template dal Knowledge Graph)")
    print("  6. Riferimenti Normativi Applicabili")
    print("  7. Riepilogo Misure di Prevenzione e Protezione")
    print("  8. Dichiarazioni e Responsabilità")


if __name__ == "__main__":
    create_dvr_template()
