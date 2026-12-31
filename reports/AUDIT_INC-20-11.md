# Incident Audit Report — INC-20-11

- **Company:** Enterprise Healthcare Network
- **System:** Core Clinical HIS / LIS
- **Scale:** 130+ clinics
- **Total events analyzed:** 70
- **Detected patterns:** `BLIND_WORK, NO_RECOVERY_ALERT`

## 1. Timeline
- **First signal (ALERT/Event):** `00:15`
- **Incident declared:** `09:20`
- **Unaccounted time (TIME_GAP):** 545.0 min (9.1 hrs)

## 2. Violated Procedures
- **Incident Escalation SOP:** `VIOLATED` — unmitigated blind window of 545.0 min (9.1 hrs) before formal declaration.
- **Monitoring & Alerting SOP:** `DEFECTIVE` — 8 services without recovery triggers.
- **Change Management SOP:** `VIOLATED` — 1 work event(s) performed while 56 PROBLEM alerts were active.

## 3. Monitoring Defects
- **8 services** had `PROBLEM` alerts without a `RESOLVED` event:
  - `icmp` (host: `unknown`, first seen `02:45`)
  - `Latch` (host: `unknown`, first seen `17:25`)
  - `Blocked` (host: `unknown`, first seen `17:07`)
  - `SQL Server` (host: `unknown`, first seen `17:37`)
  - `connected users` (host: `unknown`, first seen `16:58`)
  - `Windows` (host: `Windows`, first seen `11:00`)
  - `Cisco` (host: `unknown`, first seen `09:27`)
  - `Linux` (host: `Linux`, first seen `18:42`)

## 4. Communication / Toxicity
- **Anonymized chat excerpts:**
  - `[00:00]` **InfoSec Team** (`WORK`): "Авария системы была устранена после отката последних изменений со стороны блока по"
  - `[09:18]` **L1 Service Desk Agent B** (`CHAT`): "L1 Service Desk Agent B 09:18 [= ТП Clinical Branch #2 и кп.. ED “ угу, звонки и письма ТП в Diagnostic CenterЫ, К... [90+] 35 an = L1 Service Desk Agent A @ 09:20 ТП Regional Site"
  - `[09:37]` **Network Engineer** (`CHAT`): "Network Engineer 09:37 о+ тп в Diagnostic Centerн, к.. ED $ ВЛГ нет проблем с сетью oo cn ne ns nian nu г ТП Regional Site #3и.. ED = 92 | = | м | т) ТП Regional Site #4.. ED [ca T"
  - `[09:38]` **L1 Service Desk Agent B** (`CHAT`): "у L1 Service Desk Agent B 09:38 @ $ аможете это Core Clinical HISу написать? V Сообщение... м @ ет"
  - `[09:40]` **L1 Service Desk Agent C** (`CHAT`): "Ра L1 Service Desk Agent C 09:40 Os UW AES © Ss он обратно все возвращает (2 ТПClinical Branch #2 икп.. ED @ — Координатор ИТ 09:41 ©, на Regional Queue (Fallback Bucket) кидайте +"
  - `[09:41]` **Network Engineer** (`CHAT`): "т) ТП Regional Site #5.. @ Network Engineer 09:41 К Tivmas2siv by Aperer sr мины сс И т» @ ЕЕ Ge ПРО Meacn = one eee eee Doe yore re a ee р 200 He ts oo во onda о иван а а в < Публ"
  - `[10:14]` **L1 Service Desk Agent F** (`CHAT`): "5 ТП УК © & L1 Service Desk Agent F 10:14 <= ПРО Enterprise Healthcare Network „> ГРУПповой звонок O Завершён (51 сек.) <] Публичные каналы © (№ L1 Service Desk Agent A @ 11:31 ку "
  - `[12:22]` **Network Engineer** (`INCIDENT_OPEN`): "ae ТП в KQUH,K... ED Network Engineer 12:22 oo » Core Clinical HIS опять вылетел. ТП Regional Site #3и.. ED =. L1 Service Desk Agent A @ 12:24 т) ТП Regional Site #4.. ED + ТПимCor"
- **Game-theory note:** Pass-the-buck equilibrium — participants optimize for ticket deflection rather than incident escalation.

### 4a. Human-Factor Audit (LLM + Deterministic Fallback)

- **Toxicity Score:** `0.0`
- **Gaslighting Score:** `0.0`
- **Pass-the-Buck Score:** `0.1`

- **Management Verdict:** Communication breakdown: pass-the-buck in 1 msg(s); 
- **Maturity Assessment:** Reactive culture: blind work during crisis normalised.

- **Flagged Quotes:**
  - `[09:40]` **L1 Service Desk Agent C** (pass_the_buck): "возвращает"

## 5. Recurrence Probability (Bayesian Assessment)
- **Prior probability:** `15.0%`
- **Posterior probability:** **`41.1%`**
- **Applied likelihood ratios:**
  - `BLIND_WORK`: `×2.2`
  - `NO_RECOVERY_ALERT`: `×1.8`
- **Capped:** `False`

```text
CASCADE DIAGRAM

  [Monitoring]
    NO_RECOVERY_ALERT: 8 services
         |
         v
  [Operations]
    BLIND_WORK: 1 event(s), active alerts: 56
         |
         v
  [Support]
    RESOURCE_DEFICIT: 0 event(s)
         |
         v
  Recurrence risk: 41.1%
```

## 6. Probability Grid

Full probability grid and sensitivity analysis: see `reports/PROB_GRID_INC-20-11.md`
