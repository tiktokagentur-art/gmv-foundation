# Betriebsmodus-Vertrag V1

Dieses Dokument hält den Arbeitsvertrag für die Offline-Implementierung fest.
Der Vertrag berechnet Zustandswerte ohne Speicherung oder Betriebswirkung.
Eine Aktivierung eines Betriebsmodus erfordert einen gesonderten Schritt.
Die Zuständigkeiten nach [ADR-0003](../adr/0003-single-assignment-authority.md)
gelten weiterhin.

## Antrag und Übergang

- Der Ausgangszustand ist `NORMAL_MODE` mit `mode_epoch` 1. Die beiden
  erlaubten Modi sind `NORMAL_MODE` und `HOLIDAY_MODE`.
- Jeder Antrag enthält Zielmodus, erwartete Epoch, Rolle, Akteur, Entscheidungs-ID
  und Mandatsablauf. Nur die explizite Rolle `mode_authority` ist zugelassen.
  Die Zuordnung realer Identitäten liegt außerhalb dieses Vertrags.
- Der Mandatsablauf muss strikt nach der Prüfzeit liegen. Beide Zeitangaben
  brauchen eine Zeitzone. Der Ablauf begrenzt die Annahme des Antrags.
  Ein angenommener Modus bleibt bis zum nächsten angenommenen Wechsel bestehen.
- Die erwartete Epoch muss exakt mit der aktuellen Epoch übereinstimmen. Die
  zuständige Instanz verwendet den jeweils neuesten Zustand und führt Vergleich
  und Übernahme atomar aus. Nach einem Wechsel werden konkurrierende Anträge
  mit derselben ursprünglichen Epoch abgelehnt.
- Ein gültiger Antrag auf den aktuellen Modus gibt denselben Zustand zurück.
  Nur ein angenommener Wechsel erhöht die Epoch um 1 und ersetzt die Angaben
  zur letzten Entscheidung. Ablehnungen lassen den Zustand unverändert.

## Readback

Das Readback enthält `contract_version` (1), `mode`, `mode_epoch`,
`actor_id`, `decision_id`, `valid_until`, `previous_mode` und `new_mode`.
`valid_until` ist der Mandatsablauf als Zeitstempel mit UTC-Offset.
Im Ausgangszustand sind Akteur, Entscheidung, Ablauf und vorheriger Modus
`null`. `new_mode` gibt stets den aktuellen Modus wieder.
