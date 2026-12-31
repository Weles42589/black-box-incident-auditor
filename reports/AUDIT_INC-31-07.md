# Incident Audit Report — INC-31-07

- **Company:** Enterprise Healthcare Network
- **System:** Core Clinical HIS / LIS
- **Scale:** 130+ clinics
- **Total events analyzed:** 117
- **Detected patterns:** `NO_RECOVERY_ALERT, RESOURCE_DEFICIT`

## 1. Timeline
- **First signal (ALERT/Event):** `01:14:45`
- **Incident declared:** `14:18`
- **Unaccounted time (TIME_GAP):** 783.2 min (13.1 hrs)

## 2. Violated Procedures
- **Incident Escalation SOP:** `VIOLATED` — unmitigated blind window of 783.2 min (13.1 hrs) before formal declaration.
- **Shift & Capacity Planning SOP:** `VIOLATED` — 3 agents handling 53 incoming tickets.
- **Monitoring & Alerting SOP:** `DEFECTIVE` — 4 services without recovery triggers.

## 3. Monitoring Defects
- **4 services** had `PROBLEM` alerts without a `RESOLVED` event:
  - `ICMP` (host: `unknown`, first seen `01:16:28`)
  - `Windows` (host: `VDI Farm Node`, first seen `14:23:43`)
  - `vServer` (host: `cs-dat-ap73b`, first seen `14:20:07`)
  - `Disk` (host: `VDI Farm Node`, first seen `14:31:50`)

## 4. Communication / Toxicity
- **Resource deficit:** Only 3 support agents active during 53 incoming tickets.
- **Anonymized chat excerpts:**
  - `[03:51]` **L1 Service Desk Agent E** (`CHAT`): "a L1 Service Desk Agent E 03:51. 5+ ТП Regional Site #3и.. ED $ Если 6 человек хотел мне помочь то не доказывал бы что нет активных сессий когда я называю имя сервера и прошу сесси"
  - `[08:19]` **L1 Service Desk Agent C** (`CHAT`): "© ТП Первая линия L1 Service Desk Agent C 08:19 © Доброе утро! Очень много заявок и звонков, не открывается расписание в Core Clinical HISе, запрашивается логин\пароль A emmy) mKau"
  - `[08:37]` **L1 Service Desk Agent E** (`CHAT`): "L1 Service Desk Agent E 08:37\% 5 ТП УК © > Не доброе утро. Когда вас просят сбросить сессию не надо доказывать что нет активных! т] ТП Regional Site #5.. @® — _ (= ПРО Enterprise "
  - `[08:44]` **L2 Application Support (HIS)** (`CHAT`): "x10) L2 Application Support (HIS) 08:44 A ТП Первая линия Не - всем привет. Если ты про сессию в farm то у нас нет возможности выкидывать из нее. A сессии в VDI Platform активной у"
  - `[16:07]` **L1 Service Desk Agent E** (`CHAT`): "L1 Service Desk Agent E 16:07. (2 7 | тп Regional Site #4.. @9 $ Это не ответ на вопрос о+ ТП Regional Site #3и.. ED | L2 Application Support (HIS) % 16:08 ee а CaM вопрос To какой"
  - `[16:12]` **L1 Service Desk Agent B** (`CHAT`): "L1 Service Desk Agent B 16:12 ТПи Core Clinical HIS Me... ED $ He открывается в браузере - предлагает поставить приложение тПвDiagnostic Centerн, к... ED и меня выкинул, пишет прер"
  - `[16:21]` **L1 Service Desk Agent B** (`CHAT`): "С ТП Diagnostic Center на Бе.. @ L1 Service Desk Agent B 16:21 J С т) тп Regional Site #4... [90+] L1 Service Desk Agent E о a В приложении нет рабочих столов. Кончились видимо. &3"
  - `[16:21]` **L1 Service Desk Agent E** (`CHAT`): "ТП Clinical Branch #2 и кп.. ED L1 Service Desk Agent E 16:21.” $ Вобщем ситуация такова и никакова: настроенный VDI Platform кончился, вылогинить с сервера жуткая проблема... ТПим"
- **Game-theory note:** Pass-the-buck equilibrium — participants optimize for ticket deflection rather than incident escalation.

### 4a. Human-Factor Audit (LLM + Deterministic Fallback)

- **Toxicity Score:** `0.37`
- **Gaslighting Score:** `0.33`
- **Pass-the-Buck Score:** `0.0`

- **Management Verdict:** Communication breakdown: toxicity in 10 msg(s); gaslighting in 9 msg(s); resource deficit amplified deflection.
- **Maturity Assessment:** Reactive culture: chronic understaffing.

- **Flagged Quotes:**
  - `[03:51]` **L1 Service Desk Agent E** (toxicity): "сказки"
  - `[03:51]` **L1 Service Desk Agent E** (gaslighting): "нет активных"
  - `[08:37]` **L1 Service Desk Agent E** (toxicity): "не надо доказывать"
  - `[08:37]` **L1 Service Desk Agent E** (gaslighting): "нет активных"
  - `[08:44]` **L2 Application Support (HIS)** (toxicity): "бросать трубку"
  - `[08:44]` **L2 Application Support (HIS)** (gaslighting): "не было"
  - `[08:51]` **L1 Service Desk Agent E** (toxicity): "не верите"
  - `[08:51]` **L1 Service Desk Agent E** (gaslighting): "нет активных"

## 5. Recurrence Probability (Bayesian Assessment)
- **Prior probability:** `15.0%`
- **Posterior probability:** **`36.4%`**
- **Applied likelihood ratios:**
  - `NO_RECOVERY_ALERT`: `×1.8`
  - `RESOURCE_DEFICIT`: `×1.8`
- **Capped:** `False`

```text
CASCADE DIAGRAM

  [Monitoring]
    NO_RECOVERY_ALERT: 4 services
         |
         v
  [Support]
    RESOURCE_DEFICIT: 1 event(s)
         |
         v
  Recurrence risk: 36.4%
```

## 6. Probability Grid

Full probability grid and sensitivity analysis: see `reports/PROB_GRID_INC-31-07.md`
