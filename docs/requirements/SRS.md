# **KhetSetu** 

KhetSetu helps NGO and anganwadi field agents record farmers’ land, costs and income, and uses AI agents to send season advice and scheme alerts, answer farming questions and show what made a profit. 

## **1. What we are building** 

A field agent (an NGO or anganwadi worker) visits farmers and records their land, crops, inputs, costs and income. From that data, AI agents send the farmer season advice, alert them to government schemes they qualify for, answer farming questions and show which crop made a profit. This document says “field agent” for the human and “AI agent” for the software. 

|Role|Who|What they do|Login|
|---|---|---|---|
|Farmer|Small farmer<br>who can read a<br>little|Reads notifications, chats with the farming<br>chatbot, sees their own profit summary (read<br>only)|Phone number<br>and PIN, set up<br>by the field agent|
|Field agent|NGO or<br>anganwadi<br>worker|Records data for assigned farmers by typed<br>chat or manual form, uploads schemes, views<br>reports|Username and<br>password|
|Admin|NGO or<br>cooperative<br>office|Creates field agents, assigns farmers, approves<br>schemes, sees everything|Username and<br>password|



|AI agent|What it does|Started by|
|---|---|---|
|1. Data entry agent|Turns the field agent’s message into records,<br>shows a summary, saves only after Yes|Field agent chat|
|2. Season reminder agent|About 30 days before each season, sends the<br>farmer a plan for each field|Daily scheduler|
|3. Farmer chatbot|Answers farming questions in English or Hindi<br>using the farmer’s own field data|Farmer chat|
|4. Scheme matching agent|Reads central and state schemes, finds farmers<br>who qualify, alerts them|Scheme upload,<br>farmer profile<br>change|
|5. Balance sheet agent|Records income and reports profit by crop, field,<br>season and overall|Field agent<br>chat, farmer<br>summary page|
|6. Supervisor|Reads each chat message andpasses it to the|Everychat|



|AI agent|What it does|Started by|
|---|---|---|
||right AI agent for that user’s role|message|



Three rules apply everywhere: 

- AI agents read and write language; plain code saves data and does every calculation (profit, scheme eligibility). 

- Nothing is saved until the field agent says Yes to a summary. 

- Languages are English and Hindi now. Each farmer has a language setting, so more languages can be added later without redesign. 

## **2. Architecture** 

#### Al agents read and write; plain code saves data and does the math 



<!-- Start of picture text -->
Streamlit app<br>farmer, agent and admin pages<br>FastAPI backend<br>login and role checks<br>Supervisor agent Daily scheduler<br>reads each message and routes it by role and intent season and scheme jobs<br>Data entry Balance sheet Farmer chatbot Scheme matching Season reminder<br>saves on Yes profit and loss farming doubts scheme alerts pre-season advice<br>Service layer (plain code)<br>saves data, calculates profit, matches schemes to farmers<br>PostgreSQL Notification channels<br>farmers, entries, chat memory, notifications in-app inbox and CLI<br><!-- End of picture text -->

architecture · supervisor, 5 AI agents, service layer, database 

Every AI agent calls the language model (Gemini or Groq) through one interface, and none of them touches the database directly. 

## **3. Agent requirements** 

Must = needed in the first version, Should = next, Could = stretch. 

### **3.1 Data entry agent** 

The field agent records everything by typed chat or by a manual form; both go through the same checks and the same Yes/No step. 

1. The field agent types a message, for example “Ramesh, North Field, 50 kg urea, ₹1,350, today”. 

2. The AI agent pulls out farmer, field, item, quantity, amount and date. 

3. If something is missing or unclear, it asks one question. 

4. It shows a summary of what will be saved and asks Yes or No. 

5. On Yes the service layer saves the record; on No nothing is saved. 

|ID|Requirement|Priority|
|---|---|---|
|ENT-1|Field agent can enter data by typed chat or by a manual form; both<br>save the same records.|Must|
|ENT-2|Record a farmer profile: name, phone, village, district, state, language<br>(English or Hindi), age, gender, social category, land ownership, total<br>land in acres.|Must|
|ENT-3|Record fields: name, area in acres, soil type, irrigation source.|Must|
|ENT-4|Record crop cycles: field, crop, season, year, sowing date, area.|Must|
|ENT-5|Record inputs and costs as expense lines: category (SEED, FERTILISER,<br>PESTICIDE, LABOUR, MACHINERY, IRRIGATION, OTHER), item, quantity,<br>unit, amount, date, field.|Must|
|ENT-6|Show a summary and wait for Yes before any save; No saves nothing.|Must|
|ENT-7|Ask one question when farmer, field, amount or date is missing or<br>ambiguous.|Must|
|ENT-8|Amounts, quantities and dates are echoed back exactly and never<br>guessed; amounts must be above zero.|Must|
|ENT-9|Warn when the field areas of a farmer add up to more than their total<br>land; save only after Yes.|Should|
|ENT-10|Warn on a possible duplicate (same farmer, category, amount and<br>date).|Should|
|ENT-11|Void any entry with a reason; reports recalculate without it. Entries are<br>never deleted.|Must|



### **3.2 Season reminder agent** 

A daily job finds fields whose next season starts soon and sends the farmer a plan. 

|ID|Requirement|Priority|
|---|---|---|
|RMD-1|Admin maintains a season calendar (Kharif, Rabi, Zaid with start dates)<br>and a crop list (crop, suitable seasons, soil, water need, duration).|Must|
|RMD-2|A daily job finds every field whose next season starts in 30 days (the<br>number is a setting).|Must|
|RMD-3|For each field it builds a plan from soil, irrigation, last crop and the crop<br>list: suggested crops and preparation tasks. Suggesting a legume after a<br>cereal is advice, not a rule.|Must|
|RMD-4|The plan goes to the farmer as a notification in their language (English<br>or Hindi).|Must|
|RMD-5|One reminder per field per season; running the job again never sends a<br>duplicate.|Must|
|RMD-6|The field agent can see which reminders were sent to their farmers.|Should|
|RMD-7|A second reminder 7 days before the season starts.|Could|



### **3.3 Farmer chatbot** 

The farmer asks farming doubts and gets answers in their language, grounded in their own fields. 

|ID|Requirement|Priority|
|---|---|---|
|ADV-1|The farmer asks in English or Hindi and receives the answer in the same<br>language.|Must|
|ADV-2|Answers use the farmer’s own context: fields, soil, irrigation, current<br>crop and season.|Must|
|ADV-3|On pesticide dose, disease or anything uncertain, give general guidance,<br>say so, and tell the farmer to confirm with their field agent.|Must|
|ADV-4|An “Ask my field agent” button creates a task for the field agent with the<br>question.|Should|
|ADV-5|The chatbot is read only; it cannot add or change any data.|Must|
|ADV-6|Politely decline questions that are not about farming.|Should|
|ADV-7|Conversation history is kept per farmer.|Should|
|ADV-8|Answer from knowledge documents uploaded by the admin when<br>relevant, and say so.|Could|



### **3.4 Scheme matching agent** 

The AI reads a scheme and proposes its rules; a human approves them; plain code then matches farmers; the AI writes the alert. 

|ID|Requirement|Priority|
|---|---|---|
|SCH-1|Field agent or admin adds a scheme as text or PDF with name, level<br>(CENTRAL or STATE), state, deadline and apply link.|Must|
|SCH-2|The AI proposes structured eligibility: states, land limit, crops, farmer<br>category, gender, age range, income limit, documents needed, benefit.|Must|
|SCH-3|A human reviews and approves the rules before the scheme goes live.|Must|
|SCH-4|When a scheme goes live or a farmer’s profile changes, code (not the AI)<br>checks each farmer and returns ELIGIBLE, MAYBE (information missing)<br>or NOT ELIGIBLE with the reason for each rule.|Must|
|SCH-5|An ELIGIBLE farmer gets a notification with scheme name, benefit,<br>documents needed, deadline and link, in their language.|Must|
|SCH-6|For MAYBE, the field agent is told which detail to collect.|Should|
|SCH-7|A farmer is notified once per scheme; schemes past their deadline are<br>not matched.|Must|
|SCH-8|Field agent can mark a scheme for a farmer as Applied or Not interested.|Could|



### **3.5 Balance sheet agent** 

The field agent records income; all totals come from calculation code, never from the AI’s estimate. 

|ID|Requirement|Priority|
|---|---|---|
|BAL-1|Record income: type (SALE, SUBSIDY, OTHER), crop, quantity, unit, price,<br>buyer, date.|Must|
|BAL-2|Compute total expense, total income and profit or loss by code.|Must|
|BAL-3|Report profit or loss by crop, by field, by season and overall.|Must|
|BAL-4|Show which crop made the most profit and which made a loss.|Must|
|BAL-5|Expenses with no field are shown as general cost, or split by field area (a<br>setting).|Should|
|BAL-6|The field agent can ask in chat (“which crop made the most profit in<br>Rabi?”); the answer comes from the calculation tool and matches the<br>report.|Must|
|BAL-7|The farmer sees a simple summary per crop: kharcha (cost), kamai|Must|



|ID|Requirement|Priority|
|---|---|---|
||(income), nafa or nuksan (profit or loss), green or red.||
|BAL-8|Export the summary as CSV or PDF.|Could|



### **3.6 Supervisor** 

The supervisor is the first stop for every chat message. 

|ID|Requirement|Priority|
|---|---|---|
|SUP-1|Classify each message and pass it to exactly one AI agent.|Must|
|SUP-2|Limit routing by role, as in the table below.|Must|
|SUP-3|Scheduled jobs (season reminders, scheme matching) call their AI agents<br>directly, without the supervisor.|Must|
|SUP-4|A message that fits no agent gets a polite “I can’t help with that”.|Should|
|SUP-5|Log every AI agent call: agent name, tools called, result.|Must|



|Message from|Can reach|
|---|---|
|Farmer|Farmer chatbot only|
|Field agent|Data entry agent, balance sheet agent, scheme matching agent (adding<br>schemes), farmer chatbot|
|Admin|All AI agents|



## **4. Notifications and access** 

Notifications appear in the app’s inbox and print in the console; no WhatsApp or SMS is needed in this version. 

### **4.1 Notifications** 

|ID|Requirement|Priority|
|---|---|---|
|NTF-1|Notifications show in an in-app inbox with an unread count; each farmer<br>and field agent sees only their own.|Must|
|NTF-2|A CLI channel prints each notification to the console for development<br>and demos.|Must|
|NTF-3|Channels sit behind one interface, so WhatsApp or SMS can be added<br>later without changing the AI agents.|Should|



|ID|Requirement|Priority|
|---|---|---|
|NTF-4|Types: SEASON_REMINDER and SCHEME_MATCH (to farmers);<br>AGENT_TASK (to field agents: a farmer’s question or a missing detail).|Must|
|NTF-5|Each notification is stored in the farmer’s language (English or Hindi).<br>Language is a field, so a new language needs only new templates and<br>prompts.|Must|
|NTF-6|The same event never creates a second notification for the same person<br>(unique event key).|Must|
|NTF-7|Status is UNREAD or READ; opening a notification marks it READ.|Must|
|EXP-1|When an input has an optional expiry date, the field agent gets one<br>reminder 15 days before it. The system does not count stock.|Could|



### **4.2 Access** 

|ID|Requirement|Priority|
|---|---|---|
|ACC-1|Field agents and admins log in with username and password; farmers log<br>in with phone number and PIN set by their field agent. Passwords and<br>PINs are stored hashed.|Must|
|ACC-2|A field agent sees and edits only assigned farmers; a farmer sees only<br>their own data.|Must|
|ACC-3|Only an admin creates field agents and assigns or reassigns farmers.|Must|
|ACC-4|Every record stores who created it and when; nothing is hard-deleted.|Must|
|ACC-5|Every AI agent write and every chat action is logged with its source<br>(CHAT or FORM).|Must|



## **5. Screens** 

The app is a simple Streamlit UI (React is an alternative) with a sidebar that shows only the pages for the logged-in role. 

|Role|Page|What it shows or does|
|---|---|---|
|Farmer|Inbox|Notifications with unread count; open to mark read|
|Farmer|Ask|Chat with the farming chatbot; “Ask my field agent” button|
|Farmer|My money|Kharcha, kamai, nafa or nuksan per crop, green or red|
|Field agent|My farmers|List of assigned farmers; open one to see fields, crops, costs|
|Field agent|Chat entry|Type a message;see the summarywith Yes and No buttons|



|Role|Page|What it shows or does|
|---|---|---|
|Field agent|Forms|Manual forms for profile, field, crop cycle, expense, income|
|Field agent|Balance sheet|Profit by crop, field, season, overall; chat questions|
|Field agent|Schemes|Add a scheme, review AI-proposed rules, see matched<br>farmers|
|Field agent|Inbox|Tasks and missing-detail notices|
|Admin|Field agents|Create agents; assign and reassign farmers|
|Admin|Master data|Crop list and season calendar|
|Admin|Schemes|Approve schemes and see all matches|
|Admin|Logs|AI agent calls and audit log|



## **6. Data model** 

Every table also carries created_by, created_at, voided_at and void_reason. Costs and inputs share one expenses table, so there is no stock table. 

|Table|Key fields|
|---|---|
|users|username, password_hash, role (ADMIN, AGENT)|
|farmers|name, phone (unique), pin_hash, village, district, state, language (EN,<br>HI), age, gender, social_category, land_ownership, total_land_acres,<br>annual_income (optional), agent_id|
|fields|farmer_id, name, area_acres, soil, irrigation|
|crops|name, family, suitable_seasons, suitable_soils, water_need,<br>duration_days|
|season_calendar|name (KHARIF, RABI, ZAID), year, start_date, end_date|
|crop_cycles|field_id, crop_id, season, year, sowing_date, area_acres, status|
|expenses|farmer_id, field_id (optional), cycle_id (optional), category, item,<br>quantity, unit, amount, date, expiry_date (optional)|
|incomes|cycle_id, crop_id, type (SALE, SUBSIDY, OTHER), quantity, unit, price,<br>amount, buyer, date|
|schemes|name, level (CENTRAL, STATE), state, description, deadline, link,<br>source_text, status (DRAFT, APPROVED, CLOSED)|



|Table|Key fields|
|---|---|
|scheme_rules|scheme_id, states, min_land, max_land, crops, categories, gender,<br>min_age, max_age, max_income, documents, benefit|
|scheme_matches|scheme_id, farmer_id, result (ELIGIBLE, MAYBE, NOT_ELIGIBLE),<br>reasons, missing_fields|
|notifications|user_id, type, language, text, event_key (unique per user), status<br>(UNREAD, READ), created_at|
|chat_messages|thread_id, user_id, role, agent_name, text, created_at|
|agent_tasks|farmer_id, field_agent_id, question, status (OPEN, DONE)|
|agent_logs|agent_name, tools_called, input, result, created_at|
|audit_log|user_id, action, entity, source (CHAT, FORM), created_at|



Profit and loss are calculated from expenses and incomes, never stored. LangGraph keeps its own checkpoint tables for paused conversations. 

## **7. Non-functional requirements and stack** 

|ID|Category|Requirement|
|---|---|---|
|NFR-1|Correctness|Profit, loss and scheme eligibility are computed by code and<br>covered by unit tests; the AI only writes text and extracts<br>fields.|
|NFR-2|Safety|Every write needs a Yes; the AI agents can only call the listed<br>tools.|
|NFR-3|Structured output|AI extraction results are validated against a schema (Pydantic);<br>an invalid result triggers one retry, then a question to the user.|
|NFR-4|Provider|The AI model sits behind one interface (Gemini or Groq); if it<br>fails, the user is asked to retry and nothing is saved.|
|NFR-5|Security|Hashed passwords and PINs, token expiry, role and assignment<br>checks on every endpoint.|
|NFR-6|Idempotency|Scheduled jobs can be re-run without duplicate notifications.|
|NFR-7|Performance|A chat reply in under 10 seconds; balance sheet in under 3<br>seconds.|
|NFR-8|Testing|At least one automated test per acceptance scenario.|
|NFR-9|Language|All AI prompts and templates exist in English and Hindi; adding<br>a language adds files, not code.|



|Layer|Choice|
|---|---|
|Language and API|Python 3.11+, FastAPI|
|AI agents|LangGraph (supervisor plus five agents, with interrupt for the Yes or<br>No step)|
|Model|Gemini or Groq through an LLM interface|
|Database|PostgreSQL (SQLite for local use) with SQLAlchemy|
|Scheduler|APScheduler for the daily jobs|
|UI|Streamlit (or React)|



## **9. Out of scope and later** 

These are left out of this version on purpose and can be added without redesign. 

|Left out now|Why|How it is added later|
|---|---|---|
|Languages beyond English<br>and Hindi|Keeps prompts and<br>templates small|Add templates and prompts for a new<br>language code|
|WhatsApp, SMS and voice<br>alerts|The UI inbox and console<br>are enough for now|New channel behind the notification<br>interface|
|Stock counts and expiry<br>blocking|Farmers can manage this;<br>no agreed method yet|Add a stock table; the optional expiry<br>reminder (EXP-1) comes first|
|Pesticide safe-harvest<br>rules, crop rotation rules|Farmers know their own<br>harvest dates|Add rules as checks inside the data entry<br>agent|
|Live mandi prices and<br>weather|Needs outside data sources|Add tools that the advisory chatbot can<br>call|
|Farmer voice input|Needs speech-to-text|Add a speech step before the supervisor|



