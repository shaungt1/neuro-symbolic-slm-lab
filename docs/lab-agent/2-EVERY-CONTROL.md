<!-- Written by make-map.cjs from the source. Do not edit it here. -->

# Every control, screen by screen

This is the whole interface: **1158 fields, choices, switches, buttons, tabs and links** in 65 files of `web/src`. One row is one place in the source. A button that is repeated for every row of a list is one row here.

| What it does | How many | Does the agent need it? |
|---|---|---|
| Changes or starts something in the lab when it is pressed | 179 | Yes. It calls the same address. |
| A value of a form. It is sent when the form is saved or started | 255 | Yes. The value is a field of the request it sends. |
| Chooses what is shown, and asks the lab for it | 16 | Yes. The same address gives it the same list. |
| Fetches something and shows it, or downloads it | 46 | Yes. The same address. |
| Opens another page with something filled in | 72 | Yes, to show the person where something is. **No address today.** See part 5 of [6-DESIGN.md](6-DESIGN.md). |
| Changes only what is on the screen: opens a dialog, a tab, a filter, a row | 590 | Only to point at it or open it for the person. **No address today.** Same part. |

How to read a row: **Does** uses the words of the table above in short form. **Address** is what is called when it is used. An address after "sent with" is called later, when the form is saved. "By hand" means that a person's eyes read that row, because the program could not.

## About

`web/src/About.tsx`, 3 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 18 | About | button | (named by the data) | screen |  |
| 19 | About | button | Explain How this page is organised / Explain What the Library is for / Explain The five things you can do to a | screen |  |
| 25 | About | button | Close | screen |  |

## Again

`web/src/Again.tsx`, 7 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 50 | Bring part of another experiment into this one / Set up an experiment the way an | text | Name of the new experiment | fills in | sent with `POST experiments/from`<br>`POST experiments/{key}/from` |
| 52 | Bring part of another experiment into this one / Set up an experiment the way an | choice | Take the design from | fills in | sent with `POST experiments/from`<br>`POST experiments/{key}/from` |
| 65 | What to bring The design travels. What is measured, what the experiment has to w | button | None of it / All of it | screen |  |
| 68 | What to bring The design travels. What is measured, what the experiment has to w | tick box | (named by the data: p.name) | fills in | sent with `POST experiments/from`<br>`POST experiments/{key}/from` |
| 74 | What to bring The design travels. What is measured, what the experiment has to w | button | / Bring … over / Set it up | acts: go, load | `POST experiments/from`<br>`POST experiments/{key}/from` |
| 76 | What to bring The design travels. What is measured, what the experiment has to w | button | Cancel | screen |  |
| 85 | BringItOver | button | Bring a design from another experiment | screen |  |

## App

`web/src/App.tsx`, 13 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 163 | App | link | Skip to the page | screen |  |
| 164 | App | button | NeuroSLM LAB, start screen | screen |  |
| 166 | App | button | Loaded experiment: / No experiment / Choose one | screen |  |
| 168 | App | button | (named by the data) | reads | `GET experiments/{key}` |
| 169 | App | button | Close | reads | `GET experiments/{key}` |
| 170 | App | button | New experiment | screen |  |
| 172 | App | button | (named by the data) | screen |  |
| 173 | App | button | Guide to this page: Start screen / Guide to this page: … | screen |  |
| 174 | App | button | How this lab works | screen |  |
| 175 | App | button | Lab settings | screen |  |
| 182 | App | button | Reload the page | screen |  |
| 183 | App | button | Dismiss | screen |  |
| 184 | App | button | Dismiss | screen |  |

## Bulk

`web/src/Bulk.tsx`, 30 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 70 | Give your questions | button | / Drop a table here, or choose one Excel, CSV, TSV, JSON, JSONL or YAML. Up to 5,000 quest | acts | `POST bulk` |
| 71 | Give your questions | file | Choose a table | acts | `POST bulk`<br>sent with `DELETE bulk/{ident}`<br>`DELETE bulk/{ident}/run`<br>`GET bulk`<br>`GET bulk/{ident}`<br>`GET experiments/{key}`<br>`POST bulk/set` and 4 more |
| 72 | Or type them | long text | Questions | screen |  |
| 73 | Or type them | button | Use these | acts | `POST bulk` |
| 75 | Question sets of this experiment | button | The final test stays closed until you run it once on the Tests page / These questions need records of people.  | acts | `POST bulk/set` |
| 76 | Earlier lists | button | · · / not asked yet being asked now | reads | `GET bulk/{ident}` |
| 79 | Bulk | button | All lists | reads | `GET bulk` |
| 80 | Bulk | button | Delete (the answer to: Delete …?) | acts | `DELETE bulk/{ident}`<br>`GET bulk` |
| 82 | Bulk | button | Adds these questions to …, so you can run scored tests with them | acts | `GET experiments/{key}`<br>`POST bulk/{ident}/keep` |
| 82 | Bulk | button | Excel table | screen |  |
| 82 | Bulk | link | Excel table | reads | `GET bulk/{ident}/export` |
| 82 | Bulk | button | JSONL | screen |  |
| 82 | Bulk | link | JSONL | reads | `GET bulk/{ident}/export` |
| 82 | Bulk | button | Delete this list and its answers | screen |  |
| 83 | 1. What the table means | choice | Not in the table | acts | `PUT bulk/{ident}`<br>sent with `DELETE bulk/{ident}`<br>`DELETE bulk/{ident}/run`<br>`GET bulk`<br>`GET bulk/{ident}`<br>`GET experiments/{key}`<br>`POST bulk` and 4 more |
| 84 | When is a reply right? | button | (named by the data) | acts | `PUT bulk/{ident}` |
| 85 | When is a reply right? | text | Allowed answers | acts | `PUT bulk/{ident}`<br>sent with `DELETE bulk/{ident}`<br>`DELETE bulk/{ident}/run`<br>`GET bulk`<br>`GET bulk/{ident}`<br>`GET experiments/{key}`<br>`POST bulk` and 4 more |
| 86 | When is a reply right? | text | How far a number may be off | acts | `PUT bulk/{ident}`<br>sent with `DELETE bulk/{ident}`<br>`DELETE bulk/{ident}/run`<br>`GET bulk`<br>`GET bulk/{ident}`<br>`GET experiments/{key}`<br>`POST bulk` and 4 more |
| 88 | 2. Who answers Each model you add here answers every question in the list, so th | button | Change or add models | screen |  |
| 88 | 2. Who answers Each model you add here answers every question in the list, so th | button | Parameters | screen |  |
| 89 | Capabilities of Compare the plain model with each capability alone to see what e | button | (named by the data: what) | screen |  |
| 90 | Capabilities of Compare the plain model with each capability alone to see what e | choice | All | fills in | sent with `GET bulk/{ident}`<br>`POST bulk/set`<br>`POST bulk/{ident}/run` |
| 91 | Capabilities of Compare the plain model with each capability alone to see what e | button | Stop | acts | `DELETE bulk/{ident}/run` |
| 91 | Capabilities of Compare the plain model with each capability alone to see what e | button | Ask | acts | `GET bulk/{ident}`<br>`POST bulk/{ident}/run` |
| 93 | 3. Result One card for each model that answered, scored by the way you chose abo | one of a few | Which run the others are compared against | acts | `PUT bulk/{ident}`<br>sent with `DELETE bulk/{ident}`<br>`DELETE bulk/{ident}/run`<br>`GET bulk`<br>`GET bulk/{ident}`<br>`GET experiments/{key}`<br>`POST bulk` and 4 more |
| 98 | Every reply | button | (named by the data) | screen |  |
| 99 | Every reply | button | failed / reply / to decide / · you | screen |  |
| 100 | Every reply | button | (named by the data) | acts | `PUT bulk/{ident}/mark` |
| 100 | Every reply | button | Let the lab decide | acts | `PUT bulk/{ident}/mark` |
| 101 | Every reply | button | Show more ( left) | screen |  |

## Capabilities

`web/src/Capabilities.tsx`, 32 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 62 | KindInfo | button | Close | screen |  |
| 98 | CapabilityCard | button | (named by the data) | screen |  |
| 107 | Does the checker know right from wrong? | button | Checking… / Give it the answers with known faults | reads | `GET experiments/{key}/capabilities/{ident}/exam` |
| 124 | What if one fact were different? | choice | Questions | fills in | sent with `POST experiments/{key}/capabilities/{ident}/what-if` |
| 124 | What if one fact were different? | button | Previous | screen |  |
| 124 | What if one fact were different? | button | Next | screen |  |
| 124 | What if one fact were different? | button | Put the facts back | screen |  |
| 126 | What if one fact were different? | switch | … of … | fills in | sent with `POST experiments/{key}/capabilities/{ident}/what-if` |
| 126 | What if one fact were different? | text | … of … | fills in | sent with `POST experiments/{key}/capabilities/{ident}/what-if` |
| 136 | AskShare | button | Let every experiment use it (the answer to: Let every experiment use …?) | acts | `PUT experiments/{key}/capabilities/{ident}/shared` |
| 146 | CapabilityView | button | Change it | screen |  |
| 146 | CapabilityView | button | Remove | screen |  |
| 148 | CapabilityView | tab | At a glance | screen |  |
| 148 | CapabilityView | tab | How it works | screen |  |
| 148 | CapabilityView | tab | Properties | screen |  |
| 148 | CapabilityView | tab | Try it | screen |  |
| 152 | The files it reads | button | Open and change | screen |  |
| 154 | Who may use it | switch | Every experiment may use it | acts | `PUT experiments/{key}/capabilities/{ident}/shared` |
| 155 | The method itself | button | Change the method | screen |  |
| 155 | The method itself | button | Write a starter program | acts | `POST experiments/{key}/designs/{ident}/starter` |
| 157 | The method itself | button | Change the properties | screen |  |
| 165 | What it does to your practice questions | button | Remove it (the answer to: Remove …?) | acts | `DELETE experiments/{key}/capabilities/{ident}` |
| 184 | CapabilitiesTab | tab | Added to this experiment | screen |  |
| 184 | CapabilitiesTab | tab | Programs of this experiment | screen |  |
| 188 | What this experiment adds to a model A capability gives the model something it d | button | See what they do to a question | screen |  |
| 188 | What this experiment adds to a model A capability gives the model something it d | button | Add a capability | screen |  |
| 190 | What this experiment adds to a model A capability gives the model something it d | button | Add a capability | screen |  |
| 192 | What this experiment adds to a model A capability gives the model something it d | switch | Every experiment may use … | acts | `PUT experiments/{key}/capabilities/{ident}/shared` |
| 208 | Methods and programs that only this experiment has A method you made here is a f | button | Change the method | screen |  |
| 208 | Methods and programs that only this experiment has A method you made here is a f | button | Remove … | screen |  |
| 212 | How this experiment asks and grades The lab's own task reads the files of this e | choice | The lab's own task, from this experiment's files | acts | `PATCH experiments/{key}` |
| 215 | How this experiment asks and grades The lab's own task reads the files of this e | button | Remove it (the answer to: Remove …?) | acts | `DELETE experiments/{key}/designs/{ident}` |

## CapabilityForm

`web/src/CapabilityForm.tsx`, 59 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 34 | NeedRow | choice | None / Choose a file… | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 35 | NeedRow | button | Open and change | screen |  |
| 36 | NeedRow | button | Make them from records | screen |  |
| 36 | NeedRow | button | / Draw a graph / Make one here | screen |  |
| 37 | NeedRow | button | Bring a file | screen |  |
| 67 | / / A capability of your own | button | (named by the data) | screen |  |
| 70 | / / A capability of your own | text | Name | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 71 | / / A capability of your own | long text | What it should do here | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 72 | / / A capability of your own | long text | What you expect it to change | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 73 | / / A capability of your own | button | How it works | screen |  |
| 73 | / / A capability of your own | choice | Kind of work | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 74 | Where to find it The groups this capability is listed under. They change nothing | button | (named by the data: f.text) | screen |  |
| 76 | Where to find it The groups this capability is listed under. They change nothing | choice | (named by the data: s.label) | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 76 | Where to find it The groups this capability is listed under. They change nothing | switch | (named by the data: s.label) | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 76 | Where to find it The groups this capability is listed under. They change nothing | long text | (named by the data: s.label) | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 76 | Where to find it The groups this capability is listed under. They change nothing | text | (named by the data: s.label) | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 78 | Where to find it The groups this capability is listed under. They change nothing | choice | What addition …… is | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 78 | Where to find it The groups this capability is listed under. They change nothing | text | Name of addition …… | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 78 | Where to find it The groups this capability is listed under. They change nothing | button | Remove … / Remove addition …… | screen |  |
| 79 | Where to find it The groups this capability is listed under. They change nothing | choice | File of … | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 79 | Where to find it The groups this capability is listed under. They change nothing | long text | Content of … / Content of addition …… | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 80 | Where to find it The groups this capability is listed under. They change nothing | switch | The model reads … / The model reads this | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 81 | Where to find it The groups this capability is listed under. They change nothing | button | (named by the data: text) | screen |  |
| 83 | Where to find it The groups this capability is listed under. They change nothing | switch | Also teach it to the model | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 84 | Where to find it The groups this capability is listed under. They change nothing | choice | How it is trained | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 87 | All other settings of this training | choice | What limit …… is about | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 87 | All other settings of this training | choice | How limit …… applies | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 87 | All other settings of this training | button | Remove limit …… | screen |  |
| 88 | All other settings of this training | button | (named by the data) | screen |  |
| 89 | All other settings of this training | text | Reason of limit …… | fills in | sent with `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}` |
| 90 | All other settings of this training | button | Add a limit | screen |  |
| 94 | All other settings of this training | button | Cancel | screen |  |
| 94 | All other settings of this training | button | Back | screen |  |
| 94 | All other settings of this training | button | Next | screen |  |
| 94 | All other settings of this training | button | Saving… / Save the changes / Add it to this experiment | acts | `PATCH experiments/{key}/capabilities/{ident}`<br>`POST experiments/{key}/capabilities/new` |
| 95 | All other settings of this training | button | Leave without saving (the answer to: Leave without saving?) | screen |  |
| 101 | KindRow | button | Explain … | screen |  |
| 101 | KindRow | button | (named by the data) | screen |  |
| 116 | Add a capability | button | Create your own Describe what the model should be able to do. The lab looks for a method t | screen |  |
| 117 | Add a capability | tab | (named by the data) | screen |  |
| 117 | Add a capability | tab | From your experiments | screen |  |
| 119 | Add a capability | button | Open Pipelines | moves: go |  |
| 119 | Add a capability | button | Create your own | screen |  |
| 120 | Add a capability | button | Start from a described method | screen |  |
| 121 | Available to every experiment | button | Stop offering … | acts | `DELETE pool/{ident}` |
| 121 | Available to every experiment | button | (named by the data) | acts | `POST experiments/{key}/pool/{ident}` |
| 122 | Copy one with its files | choice | Other experiment | fills in | sent with `GET experiments/{key}`<br>`POST experiments/{key}/capabilities` |
| 122 | Copy one with its files | button | (named by the data) | acts | `POST experiments/{key}/capabilities` |
| 124 | Copy one with its files | button | Add this one | screen |  |
| 140 | Create your own capability | text | Name | fills in | sent with `POST experiments/{key}/draft` |
| 140 | Create your own capability | long text | What should it be able to do? | fills in | sent with `GET framework/recommend`<br>`POST experiments/{key}/draft` |
| 141 | What kind of work is it? | button | (named by the data) | screen |  |
| 142 | What kind of work is it? | choice | I do not know yet | narrows | sent with `GET framework/recommend` |
| 144 | What could run it | button | Use this method | screen |  |
| 145 | What could run it | button | Give it a name and choose a kind of work first | screen |  |
| 145 | What could run it | button | Start from a described one | screen |  |
| 146 | Show it examples from your files ( ) | tick box | (named by the data) | fills in | sent with `POST experiments/{key}/draft` |
| 146 | Show it examples from your files ( ) | button | Writing… / Write a draft | acts | `POST experiments/{key}/draft` |
| 147 | Show it examples from your files ( ) | button | Cancel | screen |  |

## Changes

`web/src/Changes.tsx`, 7 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 56 | What changed | button | Back to the drawing | screen |  |
| 57 | What changed | choice | Choose an adapter… / … with the model it was made from | narrows | sent with `GET models/{model}/difference`<br>`GET models/{model}/difference/{index}` |
| 58 | What changed | button | (named by the data) | moves: visualize |  |
| 63 | What changed | button | Stop | screen |  |
| 63 | What changed | button | Continue / Measure how far the numbers moved | reads | `GET models/{model}/difference/{index}` |
| 64 | What changed | switch | (named by the data) | screen |  |
| 66 | What changed | button | Layer | screen |  |

## Chat

`web/src/Chat.tsx`, 57 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 71 | Selector | button | Remove Model … / Remove Model | screen |  |
| 73 | Selector | choice | Model … model / Model model | screen |  |
| 74 | Selector | choice | Precision | screen |  |
| 75 | Selector | choice | Adapter | screen |  |
| 76 | Selector | several of a few | (named by the data) | screen |  |
| 77 | Selector | button | Turn back on | screen |  |
| 78 | Selector | button | This experiment has no models yet | moves: go |  |
| 191 | Chat | button | The question and the stages of this experiment | screen |  |
| 192 | Chat | button | Choose a model: | screen |  |
| 194 | Chat | button | Everything about this model | screen |  |
| 194 | Chat | button | Precision, adapter and comparison | screen |  |
| 194 | Chat | button | Load a model | moves: go |  |
| 195 | Chat | button | Made in this lab. Press to change the precision or to attach an add-on / An original. Press to change the prec | screen |  |
| 196 | Chat | button | off | screen |  |
| 197 | Chat | switch | (named by the data) | fills in | sent with `LIVE ws` |
| 198 | Chat | button | Add knowledge, train, make smaller, or look inside | screen |  |
| 199 | Chat | button | Chat | screen |  |
| 199 | Chat | button | Question list | screen |  |
| 200 | Chat | button | New chat | screen |  |
| 201 | Chat | button | Earlier chats | screen |  |
| 202 | Chat | button | Make test questions or training examples from this chat | screen |  |
| 203 | Chat | button | Show or hide how an answer was made | screen |  |
| 205 | Chat | button | · Same prompt, separate answers | screen |  |
| 211 | What should we test? | button | (named by the data: text) | screen |  |
| 212 | What should we test? | button | Add questions to this experiment | moves: go |  |
| 215 | What should we test? | button | (named by the data) | screen |  |
| 215 | What should we test? | button | Edit and ask again | screen |  |
| 217 | What should we test? | button | Show how this answer was made | screen |  |
| 223 | What should we test? | button | (named by the data) | screen |  |
| 223 | What should we test? | button | Show formatted answers / Show answers as plain text | screen |  |
| 223 | What should we test? | button | Ask again with the current settings | acts | `GET chats/{ident}`<br>`LIVE ws` |
| 228 | What should we test? | button | Expected answer · | screen |  |
| 230 | What should we test? | long text | Prompt | fills in | sent with `LIVE ws` |
| 232 | What should we test? | switch | (named by the data) | screen |  |
| 233 | What should we test? | button | Parameters | screen |  |
| 234 | What should we test? | button | …… on / Capabilities | screen |  |
| 235 | What should we test? | button | Stop | acts | `LIVE ws (stop)` |
| 235 | What should we test? | button | Send | acts | `GET chats/{ident}`<br>`LIVE ws` |
| 246 | What should we test? | button | Close inspector | screen |  |
| 252 | What should we test? | button | Add a model | screen |  |
| 252 | What should we test? | button | Load now | acts | `GET chats/{ident}`<br>`LIVE ws` |
| 253 | What should we test? | switch | (named by the data) | screen |  |
| 253 | What should we test? | button | Done | screen |  |
| 255 | What should we test? | choice | Association | screen |  |
| 256 | What should we test? | choice | Nobody | screen |  |
| 257 | What should we test? | button | All on | screen |  |
| 257 | What should we test? | button | All off | screen |  |
| 257 | What should we test? | several of a few | (named by the data) | screen |  |
| 258 | What should we test? | button | Add or edit capabilities | moves: go |  |
| 258 | What should we test? | button | Done | screen |  |
| 277 | Parameters | tab | (named by the data) | screen |  |
| 279 | Parameters | text | (named by the data: name) | screen |  |
| 280 | Parameters | text | Expected answer | fills in | sent with `LIVE ws` |
| 282 | Parameters | long text | System prompt | screen |  |
| 283 | Parameters | text | (named by the data: name) | screen |  |
| 284 | Parameters | list | Stop at these words | screen |  |
| 285 | Parameters | button | Done | screen |  |

## ChatTools

`web/src/ChatTools.tsx`, 22 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 51 | The plan of | button | Write it down | moves: go |  |
| 52 | There is no stage yet | button | Plan the first stage | moves: go |  |
| 57 | There is no stage yet | button | Open this stage | moves: go |  |
| 57 | There is no stage yet | button | Chat with | screen |  |
| 83 | Change this model | button | The button of each way to change the model | moves (by hand): go, openPipeline, visualize |  |
| 84 | Change this model | button | Choose or create an experiment | moves: go |  |
| 98 | Earlier chats | button | Try again | reads | `GET chats` |
| 100 | Earlier chats | text | Find a chat | screen |  |
| 102 | Earlier chats | button | · · · open now | acts | `GET chats/{ident}`<br>`LIVE ws` |
| 103 | Earlier chats | button | Remove the chat … | screen |  |
| 104 | Earlier chats | button | Show more. are left | screen |  |
| 106 | Earlier chats | button | Move to the trash (the answer to: Remove this chat?) | acts | `DELETE chats/{ident}`<br>`GET chats` |
| 131 | The examples are in | button | Back to the chat | screen |  |
| 131 | The examples are in | button | Set up the training | moves: openPipeline |  |
| 136 | Use this chat for more | button | Open an experiment first. Training examples belong to one. / | screen |  |
| 138 | Use this chat for more | text | Name | fills in | sent with `POST bulk`<br>`POST experiments/{key}/files` |
| 140 | Use this chat for more | tick box | (named by the data) | fills in | sent with `POST bulk`<br>`POST experiments/{key}/files` |
| 141 | Use this chat for more | long text | Question …… | fills in | sent with `POST bulk`<br>`POST experiments/{key}/files` |
| 142 | Use this chat for more | long text | Exactly what the model should reply / Leave it empty to read and judge the replies yourself | fills in | sent with `POST bulk`<br>`POST experiments/{key}/files` |
| 143 | What the model replied | button | I have checked this reply, and it is right | screen |  |
| 144 | What the model replied | button | Cancel | screen |  |
| 144 | What the model replied | button | Save … / Make a list of … | acts | `POST bulk`<br>`POST experiments/{key}/files` |

## Cloud

`web/src/Cloud.tsx`, 12 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 38 | CloudForm | switch | Allow training in the cloud | acts | `PUT cloud`<br>sent with `POST cloud/check` |
| 41 | CloudForm | choice | Region | screen |  |
| 42 | CloudForm | choice | Computer | screen |  |
| 43 | CloudForm | text | Hours at most | screen |  |
| 44 | CloudForm | text | Dollars at most for one run | screen |  |
| 45 | CloudForm | switch | Use spare computers | screen |  |
| 47 | CloudForm | button | Save | acts | `PUT cloud` |
| 47 | CloudForm | button | Undo | screen |  |
| 47 | CloudForm | button | Asking AWS… / Check the connection | acts | `POST cloud/check` |
| 51 | Set up AWS once | button | Copy the command | screen |  |
| 66 | Sent to your AWS storage | button | Cancel | screen |  |
| 66 | Sent to your AWS storage | button | Agree to at most … / Agree | acts | `GET jobs`<br>`POST jobs` |

## Control

`web/src/Control.tsx`, 6 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 19 | Control | switch | (named by the data) | fills in | sent with `GET models/{model}/optimizations`<br>`PATCH experiments/{key}/capabilities/{ident}`<br>`PATCH experiments/{key}/stages/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}`<br>`POST jobs` and 1 more |
| 23 | Control | several of a few | (named by the data) | fills in | sent with `GET models/{model}/optimizations`<br>`PATCH experiments/{key}/capabilities/{ident}`<br>`PATCH experiments/{key}/stages/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}`<br>`POST jobs` and 1 more |
| 25 | Control | text | … * | fills in | sent with `GET models/{model}/optimizations`<br>`PATCH experiments/{key}/capabilities/{ident}`<br>`PATCH experiments/{key}/stages/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}`<br>`POST jobs` and 1 more |
| 35 | Control | choice | Choose… / None / No … yet / No model here can do this / None | fills in | sent with `GET models/{model}/optimizations`<br>`PATCH experiments/{key}/capabilities/{ident}`<br>`PATCH experiments/{key}/stages/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}`<br>`POST jobs` and 1 more |
| 36 | Control | button | Add … | screen |  |
| 38 | Control | text | … * | fills in | sent with `GET models/{model}/optimizations`<br>`PATCH experiments/{key}/capabilities/{ident}`<br>`PATCH experiments/{key}/stages/{ident}`<br>`POST experiments/{key}/capabilities/new`<br>`POST experiments/{key}/uploads/{token}`<br>`POST jobs` and 1 more |

## DataEdit

`web/src/DataEdit.tsx`, 34 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 30 | Simple | switch | Row …… / File / … …… / Row …… …… / File …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 31 | Simple | text | Row …… / File / … …… / Row …… …… / File …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 33 | Simple | long text | Row …… / File / … …… / Row …… …… / File …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 33 | Simple | text | Row …… / File / … …… / Row …… …… / File …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 42 | ValueEditor | button | Remove … …… / Remove Row …… …… / Remove File …… | screen |  |
| 43 | ValueEditor | button | Move … up | screen |  |
| 43 | ValueEditor | button | Move … down | screen |  |
| 43 | ValueEditor | button | Remove … | screen |  |
| 46 | ValueEditor | button | Add to | screen |  |
| 51 | ValueEditor | button | Remove … | screen |  |
| 54 | ValueEditor | text | Name of a new field in … / Name of a new field in Row …… / Name of a new field in File | screen |  |
| 55 | ValueEditor | choice | What the new field in … holds / What the new field in Row …… holds / What the new field in File holds | screen |  |
| 56 | ValueEditor | button | Add the field | screen |  |
| 68 | Rows | text | Find a row | screen |  |
| 68 | Rows | button | Add a row | screen |  |
| 69 | Rows | text | Name of a new column | screen |  |
| 69 | Rows | button | Add the column | screen |  |
| 70 | Rows | button | (named by the data) | screen |  |
| 70 | Rows | button | Open | screen |  |
| 70 | Rows | switch | … of row …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 70 | Rows | text | … of row …… | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 70 | Rows | button | Remove row …… | screen |  |
| 71 | Rows | button | Previous rows | screen |  |
| 71 | Rows | button | Next rows | screen |  |
| 72 | Row | button | Back to the table | screen |  |
| 106 | Change … / New: … | text | Name of the file | fills in | sent with `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 107 | Describe it in words and let the assistant write a draft | long text | Describe the file | fills in | sent with `POST experiments/{key}/draft` |
| 107 | Describe it in words and let the assistant write a draft | button | Writing… / Write a draft | acts | `POST experiments/{key}/draft` |
| 109 | Describe it in words and let the assistant write a draft | tab | As a form | screen |  |
| 109 | Describe it in words and let the assistant write a draft | tab | As text | screen |  |
| 111 | Describe it in words and let the assistant write a draft | long text | Contents as text | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/draft`<br>`POST experiments/{key}/files` |
| 112 | Describe it in words and let the assistant write a draft | button | Save the changes / Make the file | acts | `PATCH experiments/{key}/files/{rid}`<br>`POST experiments/{key}/files` |
| 112 | Describe it in words and let the assistant write a draft | button | Cancel | screen |  |
| 113 | Describe it in words and let the assistant write a draft | button | Leave without saving (the answer to: Leave without saving your changes?) | screen |  |

## Designer

`web/src/Designer.tsx`, 34 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 37 | Editor | button | (named by the data) | screen |  |
| 41 | Editor | text | Name | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 42 | Editor | choice | Shape | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 43 | Editor | choice | Family | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 44 | Editor | choice | Place | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 45 | Editor | choice | Stage | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 46 | Editor | long text | Simple | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 47 | Editor | long text | What | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 48 | Editor | long text | How | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 49 | Editor | long text | Why | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 50 | Editor | long text | Limits | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 51 | Editor | long text | Cost | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 52 | Editor | long text | Proof | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 53 | Editor | long text | Example | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 56 | Editor | text | Property name …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 57 | Editor | text | Property label …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 58 | Editor | choice | Property kind …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 60 | Editor | text | Property options …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 61 | Editor | text | Property value …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 62 | Editor | text | Property help …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 63 | Editor | button | Remove property …… | screen |  |
| 64 | Editor | button | Add a property | screen |  |
| 68 | Editor | text | File role …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 69 | Editor | text | File label …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 70 | Editor | choice | File kind …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 71 | Editor | text | File why …… | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 72 | Editor | tick box | (named by the data) | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 73 | Editor | tick box | (named by the data) | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 74 | Editor | button | Remove file …… | screen |  |
| 75 | Editor | button | Add a file it reads | screen |  |
| 76 | Editor | text | Measures | fills in | sent with `PATCH experiments/{key}/designs/{ident}` |
| 86 | Editor | button | Back | screen |  |
| 87 | Editor | button | Save | acts | `PATCH experiments/{key}/designs/{ident}` |
| 88 | Editor | button | Next | screen |  |

## Details

`web/src/Details.tsx`, 11 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 19 | Optimizations | button | planned | screen |  |
| 20 | Optimizations | button | Use it in Chat / Set it up | moves: go, openPipeline |  |
| 20 | Optimizations | button | Start an experiment for this | moves: create |  |
| 20 | Optimizations | button | Stop using it in this experiment / Put on the experiment's plan | acts | `PATCH experiments/{key}` |
| 33 | ModelDetails | button | Close details | screen |  |
| 35 | ModelDetails | button | Visualize | moves: visualize |  |
| 35 | ModelDetails | button | All models | moves: go |  |
| 44 | Its papers Both are put together from the lab's own records. The card is for peo | button | Model card | screen |  |
| 44 | Its papers Both are put together from the lab's own records. The card is for peo | link | Model card | reads | `GET models/{model}/card` |
| 44 | Its papers Both are put together from the lab's own records. The card is for peo | button | Parts list | screen |  |
| 44 | Its papers Both are put together from the lab's own records. The card is for peo | link | Parts list | reads | `GET models/{model}/parts` |

## Experiments

`web/src/Experiments.tsx`, 82 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 101 | Profile | button | Visualize | moves: go |  |
| 101 | Profile | button | Open Chat | moves: go |  |
| 107 | Profile | tab | (named by the data: what) | screen |  |
| 118 | Profile | tab | (named by the data: what) | screen |  |
| 209 | StageMap | button | Plan the first stage | screen |  |
| 213 | StageMap | button | No objective written for this stage yet. | screen |  |
| 236 | DesignList | button | (named by the data) | screen |  |
| 240 | DesignList | text | In a few words | fills in | sent with `PATCH experiments/{key}` |
| 241 | DesignList | long text | Why it matters, and what it does to the results | fills in | sent with `PATCH experiments/{key}` |
| 243 | DesignList | button | Delete … / Delete this line | screen |  |
| 263 | Documents that describe this objective | button | Choose documents | screen |  |
| 268 | Documents that describe this objective | link | (named by the data) | reads | `GET experiments/{key}/files/{rid}/raw` |
| 269 | Documents that describe this objective | button | Unlink … | acts | `PATCH experiments/{key}/files/{rid}` |
| 275 | Which documents describe this objective? | tick box | (named by the data: r.name) | acts | `PATCH experiments/{key}/files/{rid}` |
| 278 | Which documents describe this objective? | button | Done | screen |  |
| 306 | Overview | button | Edit the objective | screen |  |
| 313 | Overview | text | Name of the experiment | fills in | sent with `PATCH experiments/{key}` |
| 315 | Overview | choice | What kind of experiment is it? | fills in | sent with `PATCH experiments/{key}` |
| 317 | Overview | choice | How far along is it? | fills in | sent with `PATCH experiments/{key}` |
| 319 | Overview | choice | Which measurement decides it? | fills in | sent with `PATCH experiments/{key}` |
| 321 | Overview | text | Lowest result that still counts, in % | fills in | sent with `PATCH experiments/{key}` |
| 323 | Overview | text | Result you are aiming at, in % | fills in | sent with `PATCH experiments/{key}` |
| 325 | Overview | text | Most you will accept losing, in % | fills in | sent with `PATCH experiments/{key}` |
| 328 | Overview | long text | In a sentence or two, what is this experiment? | fills in | sent with `PATCH experiments/{key}` |
| 330 | Overview | long text | What do you want to find out? | fills in | sent with `PATCH experiments/{key}` |
| 332 | Overview | long text | What do you expect to happen? | fills in | sent with `PATCH experiments/{key}` |
| 334 | Overview | long text | The objective in full | fills in | sent with `PATCH experiments/{key}` |
| 335 | Overview | switch | (named by the data) | fills in | sent with `PATCH experiments/{key}` |
| 336 | Overview | button | Save the objective | acts | `PATCH experiments/{key}` |
| 336 | Overview | button | Cancel | screen |  |
| 362 | Where this experiment lives | button | Copy the path | screen |  |
| 363 | Where this experiment lives | button | Export as a zip | screen |  |
| 363 | Where this experiment lives | link | Export as a zip | reads | `GET experiments/{key}/export` |
| 393 | Where this experiment lives | button | Undo | screen |  |
| 393 | Where this experiment lives | button | Save | acts | `PATCH experiments/{key}` |
| 425 | Holdings | button | Open the … tab of this experiment | screen |  |
| 447 | WhereItStands | button | Open the stages / Plan the first stage | screen |  |
| 448 | WhereItStands | button | See every measurement | screen |  |
| 469 | PromptsAndMarking | long text | Instructions given with every question | fills in | sent with `PATCH experiments/{key}` |
| 474 | PromptsAndMarking | choice | An answer counts as right when | fills in | sent with `PATCH experiments/{key}` |
| 475 | PromptsAndMarking | list | Allowed answers | fills in | sent with `PATCH experiments/{key}` |
| 476 | PromptsAndMarking | list | Fields that must match | fills in | sent with `PATCH experiments/{key}` |
| 476 | PromptsAndMarking | text | Field that names the decision | fills in | sent with `PATCH experiments/{key}` |
| 477 | PromptsAndMarking | text | The answer that matters most | fills in | sent with `PATCH experiments/{key}` |
| 478 | PromptsAndMarking | text | Allowed difference | fills in | sent with `PATCH experiments/{key}` |
| 484 | PromptsAndMarking | button | Draft data with the assistant | screen |  |
| 485 | PromptsAndMarking | button | Copy the description of what is needed | screen |  |
| 486 | PromptsAndMarking | button | Download it as a file | screen |  |
| 486 | PromptsAndMarking | link | Download it as a file | reads | `GET experiments/{key}/brief` |
| 489 | PromptsAndMarking | button | Undo | screen |  |
| 489 | PromptsAndMarking | button | Save | acts | `PATCH experiments/{key}` |
| 503 | Draft data with the assistant | button | Connect an assistant | moves: openSettings |  |
| 506 | Files it may read ( ) | tick box | (named by the data) | fills in | sent with `POST assistant/ask` |
| 507 | Files it may read ( ) | long text | Message to the assistant | fills in | sent with `POST assistant/ask` |
| 507 | Files it may read ( ) | button | Send | acts | `POST assistant/ask` |
| 523 | Models it starts from The untouched models this experiment works with. They belo | button | Add a model | screen |  |
| 525 | Models it starts from The untouched models this experiment works with. They belo | button | Remove | screen |  |
| 526 | Models it starts from The untouched models this experiment works with. They belo | button | Look inside | moves: visualize |  |
| 526 | Models it starts from The untouched models this experiment works with. They belo | button | Remove … from this experiment | screen |  |
| 529 | Models it made Every model and adapter this experiment produced, each saying wha | button | Open the stages | screen |  |
| 530 | Models it made Every model and adapter this experiment produced, each saying wha | button | Look inside | moves: visualize |  |
| 533 | Add a model to this experiment | button | Add … | acts | `PATCH experiments/{key}` |
| 534 | Add a model to this experiment | button | Download another model | moves: go |  |
| 535 | Add a model to this experiment | button | Remove it (the answer to: Remove … from this experiment?) | acts | `PATCH experiments/{key}` |
| 545 | Chats | button | Try again | reads | `GET runs` |
| 549 | Trace, facts and metrics | button | Copy the answer | screen |  |
| 549 | Trace, facts and metrics | button | Copy the full record | screen |  |
| 549 | Trace, facts and metrics | button | Move to trash | acts | `DELETE runs/{run}`<br>`GET runs` |
| 582 | Notes | long text | What you want to remember | fills in | sent with `POST experiments/{key}/notes` |
| 585 | What is this note about? | tick box | (named by the data) | fills in | sent with `POST experiments/{key}/notes` |
| 586 | What is this note about? | button | Add this note | acts | `GET experiments/{key}`<br>`GET experiments/{key}/notes`<br>`POST experiments/{key}/notes` |
| 587 | What is this note about? | button | Clear | screen |  |
| 593 | What is this note about? | button | Change it / Write it | screen |  |
| 595 | What is this note about? | long text | Conclusion | fills in | sent with `PATCH experiments/{key}` |
| 596 | What is this note about? | button | Save the conclusion | acts | `GET experiments/{key}`<br>`GET experiments/{key}/notes`<br>`PATCH experiments/{key}` |
| 597 | What is this note about? | button | Cancel | screen |  |
| 611 | What is this note about? | button | Remove the note of … | screen |  |
| 616 | What is this note about? | button | Remove the note (the answer to: Remove this note?) | acts | `DELETE experiments/{key}/notes/{ident}`<br>`GET experiments/{key}`<br>`GET experiments/{key}/notes` |
| 636 | Report of this experiment Everything this experiment holds, as one document: the | button | Building… / Build it again / Build the report | reads | `GET experiments/{key}/report` |
| 637 | Report of this experiment Everything this experiment holds, as one document: the | button | (named by the data) | screen |  |
| 637 | Report of this experiment Everything this experiment holds, as one document: the | button | Download | screen |  |
| 638 | Report of this experiment Everything this experiment holds, as one document: the | link | Download | reads | `GET experiments/{key}/report` |

## Explain

`web/src/Explain.tsx`, 9 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 51 | Entry | button | (named by the data) | screen |  |
| 54 | Entry | link | (named by the data) | screen |  |
| 66 | Explain | button | What is …? / What is …? | screen |  |
| 114 | Methods that can be added to a model | text | Search the methods | narrows | sent with `GET catalogue` |
| 117 | Methods that can be added to a model | choice | Family | narrows | sent with `GET catalogue` |
| 127 | Methods that can be added to a model | button | (named by the data) | screen |  |
| 132 | Methods that can be added to a model | button | Use this one | acts | `GET framework`<br>`POST experiments/{key}/designs` |
| 139 | Methods that can be added to a model | button | Close | screen |  |
| 150 | Lookup | button | Look up … in the catalogue of methods | screen |  |

## Files

`web/src/Files.tsx`, 66 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 37 | Shape | button | (named by the data) | screen |  |
| 70 | Check before adding The lab reads each file and guesses what it is. Nothing join | text | Name | fills in | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>sent with `GET assistant`<br>`GET build`<br>`GET experiments/{key}/questions/{rid}`<br>`GET jobs`<br>`GET kinds`<br>`GET pipelines` and 14 more |
| 71 | Check before adding The lab reads each file and guesses what it is. Nothing join | choice | Type | fills in | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>`GET uploads/{token}/{file}`<br>sent with `GET assistant`<br>`GET build`<br>`GET experiments/{key}/questions/{rid}`<br>`GET jobs`<br>`GET kinds`<br>`GET pipelines` and 13 more |
| 72 | Check before adding The lab reads each file and guesses what it is. Nothing join | choice | Purpose | fills in | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>sent with `GET assistant`<br>`GET build`<br>`GET experiments/{key}/questions/{rid}`<br>`GET jobs`<br>`GET kinds`<br>`GET pipelines` and 14 more |
| 73 | Check before adding The lab reads each file and guesses what it is. Nothing join | button | Leave this file out | screen |  |
| 78 | Check before adding The lab reads each file and guesses what it is. Nothing join | button | Match the columns | screen |  |
| 80 | Preview | text | Where the facts come from | fills in | sent with `POST experiments/{key}/uploads/{token}` |
| 80 | Preview | text | Who or what made them | fills in | sent with `POST experiments/{key}/uploads/{token}` |
| 84 | An assistant wrote these answers. Are they right? | one of a few | Are the answers an assistant wrote right? | fills in | sent with `POST experiments/{key}/uploads/{token}` |
| 87 | An assistant wrote these answers. Are they right? | text | Confirmed by | fills in | sent with `POST experiments/{key}/uploads/{token}` |
| 90 | An assistant wrote these answers. Are they right? | button | Add | acts | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>`POST experiments/{key}/uploads/{token}` |
| 90 | An assistant wrote these answers. Are they right? | button | Cancel | reads | `GET experiments`<br>`GET experiments/{key}`<br>`GET models` |
| 104 | Drop | button | / Single files or one zip. Programs and weight files are refused. | acts | `GET uploads/{token}/{file}`<br>`POST experiments/{key}/uploads` |
| 106 | Drop | file | Choose files | acts | `GET uploads/{token}/{file}`<br>`POST experiments/{key}/uploads`<br>sent with `POST experiments/{key}/imports`<br>`POST experiments/{key}/uploads/{token}`<br>`POST imports/try` |
| 115 | Write a file | choice | Type | fills in | sent with `POST experiments/{key}/files` |
| 116 | Write a file | text | Name | fills in | sent with `POST experiments/{key}/files` |
| 117 | Write a file | choice | Purpose | fills in | sent with `POST experiments/{key}/files` |
| 118 | Write a file | long text | Contents | fills in | sent with `POST experiments/{key}/files` |
| 119 | Write a file | button | Save | acts | `POST experiments/{key}/files` |
| 119 | Write a file | button | Start from the example | screen |  |
| 131 | Check the data Looks for the mistakes that make a score meaningless: changed fil | button | / Run the checks | reads | `GET experiments/{key}/quality` |
| 132 | Check the data Looks for the mistakes that make a score meaningless: changed fil | button | Count tokens | reads | `GET experiments/{key}/lengths` |
| 141 | Build | choice | things / links / ontology | fills in | sent with `POST experiments/{key}/graphs` |
| 143 | Build | text | Name of the graph | fills in | sent with `POST experiments/{key}/graphs` |
| 144 | Build | button | Build the graph | acts | `POST experiments/{key}/graphs` |
| 155 | Are the answers right? | text | Your name | screen |  |
| 155 | Are the answers right? | button | The answers are right | acts | `PATCH experiments/{key}/files/{rid}` |
| 155 | Are the answers right? | button | Take this back | acts | `PATCH experiments/{key}/files/{rid}` |
| 157 | Are the answers right? | button | Download the sheet | screen |  |
| 157 | Are the answers right? | link | Download the sheet | reads | `GET experiments/{key}/files/{rid}/sheet` |
| 157 | Are the answers right? | button | Bring it back | acts | `GET experiments/{key}`<br>`POST experiments/{key}/files/{rid}/sheet` |
| 158 | Are the answers right? | file | Choose the filled-in sheet | acts | `GET experiments/{key}`<br>`POST experiments/{key}/files/{rid}/sheet`<br>sent with `PATCH experiments/{key}/files/{rid}` |
| 168 | Actions | button | More for … | screen |  |
| 169 | Actions | text | File name | acts | `PATCH experiments/{key}/files/{rid}` |
| 170 | Actions | text | Note | acts | `PATCH experiments/{key}/files/{rid}` |
| 172 | Actions | text | Group | acts | `PATCH experiments/{key}/files/{rid}` |
| 179 | Actions | button | Open | screen |  |
| 179 | Actions | button | Download | screen |  |
| 179 | Actions | link | Download | screen |  |
| 179 | Actions | button | Remove | screen |  |
| 180 | Actions | button | Remove (the answer to: Remove …?) | acts | `DELETE experiments/{key}/files/{rid}` |
| 195 | Records | choice | Records behind the questions | acts | `PATCH experiments/{key}/files/{rid}` |
| 202 | Records | text | The part of a row that may be used | acts | `PATCH experiments/{key}/files/{rid}` |
| 222 | Attaches | tick box | Its objective / Its measurements / Its notes and write-up | acts | `PATCH experiments/{key}/files/{rid}` |
| 247 | Row | button | (named by the data) | screen |  |
| 254 | Row | button | Nobody's name is on these answers yet, so scores from them are marked drafts. Put your name to them when you h | screen |  |
| 255 | Row | button | Read | screen |  |
| 256 | Row | button | Edit | screen |  |
| 275 | Data of this experiment Every file this experiment holds, and no other experimen | button | Add data | screen |  |
| 275 | Data of this experiment Every file this experiment holds, and no other experimen | button | Draw a knowledge graph | screen |  |
| 275 | Data of this experiment Every file this experiment holds, and no other experimen | button | Make a graph for each question | screen |  |
| 275 | Data of this experiment Every file this experiment holds, and no other experimen | button | Data tools | screen |  |
| 278 | Data of this experiment Every file this experiment holds, and no other experimen | button | (named by the data: what) | screen |  |
| 284 | Data of this experiment Every file this experiment holds, and no other experimen | button | Add data | screen |  |
| 288 | Add data to | button | Type it in instead | screen |  |
| 288 | Add data to | button | What must a file look like? | screen |  |
| 307 | AboutFile | button | Change / Confirm | screen |  |
| 308 | AboutFile | button | : | screen |  |
| 309 | AboutFile | text | Name | fills in | sent with `PATCH experiments/{key}/files/{rid}` |
| 309 | AboutFile | choice | Purpose | fills in | sent with `PATCH experiments/{key}/files/{rid}` |
| 309 | AboutFile | text | Where the facts come from | fills in | sent with `PATCH experiments/{key}/files/{rid}` |
| 310 | AboutFile | long text | What this file is, in your own words | fills in | sent with `PATCH experiments/{key}/files/{rid}` |
| 311 | AboutFile | button | Save the description | acts | `PATCH experiments/{key}/files/{rid}` |
| 311 | AboutFile | button | Read the file | screen |  |
| 315 | Technical details | button | Close without saving (the answer to: Close without saving?) | screen |  |
| 322 | Supporting documents Papers, notes and pictures that explain this experiment. Th | button | Write a note | screen |  |

## Folders

`web/src/Folders.tsx`, 21 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 24 | Where your models are Keep models on any drive and use them here. The lab only r | button | Looking… / Refresh | acts | `GET folders`<br>`POST refresh` |
| 26 | Where your models are Keep models on any drive and use them here. The lab only r | button | (named by the data) | screen |  |
| 27 | Where your models are Keep models on any drive and use them here. The lab only r | button | Put new downloads here | acts | `GET folders`<br>`PUT folders/downloads` |
| 27 | Where your models are Keep models on any drive and use them here. The lab only r | button | Remove from the lab | screen |  |
| 29 | Add a folder | button | Add | acts | `GET folders`<br>`POST folders` |
| 30 | Add a folder | text | Full path | fills in | sent with `DELETE folders`<br>`POST folders`<br>`PUT folders/downloads` |
| 30 | Add a folder | button | Browse | screen |  |
| 30 | Add a folder | button | Add | acts | `GET folders`<br>`POST folders` |
| 32 | Add a folder | button | Remove from the lab (the answer to: Stop using this folder?) | acts | `DELETE folders`<br>`GET folders` |
| 40 | Choose a folder | button | Up one level | reads | `GET folders/browse` |
| 40 | Choose a folder | button | (named by the data) | reads | `GET folders/browse` |
| 41 | Choose a folder | button | Cancel | screen |  |
| 41 | Choose a folder | button | Use this folder | screen |  |
| 61 | Protection | button | Protect it / Check every byte again | acts | `GET jobs`<br>`POST jobs` |
| 61 | Protection | button | Unlock | acts | `GET jobs`<br>`POST jobs` |
| 61 | Protection | button | Accept these files | screen |  |
| 62 | Protection | button | Make a full copy in | moves: openPipeline |  |
| 63 | Protection | button | Accept (the answer to: Accept the files as they are now?) | acts | `GET jobs`<br>`POST jobs` |
| 78 | Where it is kept | choice | Move it to | fills in | sent with `POST jobs` |
| 78 | Where it is kept | button | Move | screen |  |
| 80 | Where it is kept | button | Move (the answer to: Move …?) | acts | `GET jobs`<br>`POST jobs` |

## Formats

`web/src/Formats.tsx`, 14 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 38 | 1. Where will it run? | button | (named by the data) | screen |  |
| 40 | 2. Format | button | Not for this model | screen |  |
| 42 | 3. Variation Fewer bits make a smaller file that loses more. Start with the larg | button | bits Needs calibration texts. | screen |  |
| 48 | What to know first ( ) | link | (named by the data) | screen |  |
| 49 | What to know first ( ) | button | Install its tool | acts | `GET jobs`<br>`POST jobs` |
| 50 | What to know first ( ) | button | Make a folder for the other computer | screen |  |
| 51 | What to know first ( ) | button | It can be made here | screen |  |
| 67 | Checks | button | Check again / Check this copy | moves: openPipeline |  |
| 72 | Was it compressed correctly? The copy is compared with the model it was made fro | button | You said fine / not fine . Undo | acts | `GET models/{model}/checks`<br>`PUT models/{model}/checks/{row}` |
| 72 | Was it compressed correctly? The copy is compared with the model it was made fro | button | …: I looked, it is fine | acts | `GET models/{model}/checks`<br>`PUT models/{model}/checks/{row}` |
| 72 | Was it compressed correctly? The copy is compared with the model it was made fro | button | …: I looked, it is not fine | acts | `GET models/{model}/checks`<br>`PUT models/{model}/checks/{row}` |
| 73 | Was it compressed correctly? The copy is compared with the model it was made fro | button | Reading… / Ask the assistant | acts: openSettings | `POST models/{model}/checks/ask` |
| 73 | Was it compressed correctly? The copy is compared with the model it was made fro | button | Copy for an agent | screen |  |
| 73 | Was it compressed correctly? The copy is compared with the model it was made fro | button | Copy the command | screen |  |

## Graph

`web/src/Graph.tsx`, 10 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 37 | Knowledge graph / Knowledge graph Drawn from …, a file of the loaded experiment. | button | Explore graph | moves: go |  |
| 50 | Knowledge graph / Knowledge graph Drawn from …, a file of the loaded experiment. | button | (named by the data) | moves: go |  |
| 52 | Knowledge graph / Knowledge graph Drawn from …, a file of the loaded experiment. | choice | Explore | screen |  |
| 53 | Knowledge graph / Knowledge graph Drawn from …, a file of the loaded experiment. | choice | Depth | screen |  |
| 55 | Knowledge graph / Knowledge graph Drawn from …, a file of the loaded experiment. | button | (named by the data) | screen |  |
| 69 | Knowledge graph | button | Change this graph | screen |  |
| 69 | Knowledge graph | button | Make one for each question | screen |  |
| 69 | Knowledge graph | button | Make a graph | screen |  |
| 70 | Knowledge graph | choice | Graph | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{name}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`PUT experiments/{key}/graphs` |
| 71 | Knowledge graph | choice | Question | narrows | sent with `GET experiments/{key}/graphs/{name}` |

## GraphEdit

`web/src/GraphEdit.tsx`, 41 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 61 | Change: … / Make a knowledge graph | text | Name of the graph | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`PUT experiments/{key}/graphs` |
| 62 | Change: … / Make a knowledge graph | choice | Question this graph belongs to | fills in | `GET experiments/{key}/graphs/{rid}/edit`<br>sent with `GET experiments/{key}/files/{rid}`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 63 | Change: … / Make a knowledge graph | choice | Ontology to check against | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 64 | Change: … / Make a knowledge graph | button | Add a thing | screen |  |
| 64 | Change: … / Make a knowledge graph | button | Now click the other thing / Link this thing | screen |  |
| 64 | Change: … / Make a knowledge graph | button | Undo | screen |  |
| 66 | Change: … / Make a knowledge graph | tab | Things | screen |  |
| 66 | Change: … / Make a knowledge graph | tab | Links | screen |  |
| 66 | Change: … / Make a knowledge graph | tab | From a text | screen |  |
| 67 | Change: … / Make a knowledge graph | choice | Thing | narrows | sent with `GET experiments/{key}/graphs/{rid}/edit` |
| 68 | Change: … / Make a knowledge graph | text | Name | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 68 | Change: … / Make a knowledge graph | text | Kind | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 70 | Change: … / Make a knowledge graph | text | Id | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 71 | Change: … / Make a knowledge graph | text | (named by the data: k) | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 71 | Change: … / Make a knowledge graph | button | Remove … | screen |  |
| 72 | Change: … / Make a knowledge graph | text | Name of a new property | screen |  |
| 72 | Change: … / Make a knowledge graph | button | Add | screen |  |
| 73 | Change: … / Make a knowledge graph | button | Remove and its links | screen |  |
| 74 | Change: … / Make a knowledge graph | text | Name of the next link | narrows | sent with `GET experiments/{key}/files/{rid}` |
| 75 | Change: … / Make a knowledge graph | text | Link …… | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`GET experiments/{key}/graphs/{rid}/edit`<br>`POST experiments/{key}/draft`<br>`PUT experiments/{key}/graphs` |
| 75 | Change: … / Make a knowledge graph | button | Remove link …… | screen |  |
| 76 | Change: … / Make a knowledge graph | long text | Text with the facts | fills in | sent with `POST experiments/{key}/draft` |
| 76 | Change: … / Make a knowledge graph | button | Drawing… / Draft the graph | acts | `POST experiments/{key}/draft` |
| 78 | Change: … / Make a knowledge graph | button | Save the changes / Make the graph | acts | `PUT experiments/{key}/graphs` |
| 78 | Change: … / Make a knowledge graph | button | Cancel / Close | screen |  |
| 79 | Change: … / Make a knowledge graph | text | Name of the copy | fills in | sent with `GET experiments/{key}/files/{rid}`<br>`PUT experiments/{key}/graphs` |
| 79 | Change: … / Make a knowledge graph | button | Save as a new graph | acts | `PUT experiments/{key}/graphs` |
| 80 | Change: … / Make a knowledge graph | button | Leave without saving (the answer to: Leave without saving your changes?) | screen (by hand) |  |
| 93 | GraphFromRecords | choice | Part …… / Id …… / Name …… / From …… / To …… / Value of the first …… / Value of the second …… | fills in | sent with `GET experiments/{key}/files/{rid}/graph-map`<br>`POST experiments/{key}/graphs/generate` |
| 97 | For the questions in | tick box | (named by the data) | fills in | sent with `POST experiments/{key}/graphs/generate` |
| 98 | What becomes a thing | text | Kind …… | fills in | sent with `GET experiments/{key}/files/{rid}/graph-map`<br>`POST experiments/{key}/graphs/generate` |
| 98 | What becomes a thing | button | Remove … | screen |  |
| 99 | What becomes a thing | button | Add a kind of thing | screen |  |
| 100 | What is linked | text | Link name …… | fills in | sent with `GET experiments/{key}/files/{rid}/graph-map`<br>`POST experiments/{key}/graphs/generate` |
| 100 | What is linked | button | Remove link … | screen |  |
| 101 | What is linked | button | Add a link | screen |  |
| 102 | What is linked | text | Name of the file | fills in | sent with `POST experiments/{key}/graphs/generate` |
| 102 | What is linked | choice | Nothing | fills in | sent with `POST experiments/{key}/graphs/generate` |
| 104 | The first graph, for the question | button | Make the graphs | acts | `POST experiments/{key}/graphs/generate` |
| 104 | The first graph, for the question | button | Show the first one | acts | `POST experiments/{key}/graphs/generate` |
| 104 | The first graph, for the question | button | Cancel | screen |  |

## Guide

`web/src/Guide.tsx`, 6 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 41 | Guide | tab | How it works | screen |  |
| 41 | Guide | tab | Parts | screen |  |
| 41 | Guide | tab | Step by step | screen |  |
| 41 | Guide | tab | Words and rules | screen |  |
| 43 | Guide | button | Walk me through this page stops. Each one points at the real part of the page. Nothing is  | screen |  |
| 47 | Guide | button | Show me where it is | screen |  |

## Help

`web/src/Help.tsx`, 5 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 32 | How this lab works | tab | First steps | screen |  |
| 33 | How this lab works | tab | The pages | screen |  |
| 34 | How this lab works | tab | Rules of the lab | screen |  |
| 39 | How this lab works | button | Browse the methods that can be added to a model | screen |  |
| 70 | How this lab works | button | Close | screen |  |

## History

`web/src/History.tsx`, 4 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 16 | HistoryTab | button | Try again | reads | `GET experiments/{key}/history` |
| 23 | What happened, newest first Everything that happened in this experiment, newest  | button | (named by the data) | screen |  |
| 24 | What happened, newest first Everything that happened in this experiment, newest  | button | Open …: … | screen |  |
| 25 | What happened, newest first Everything that happened in this experiment, newest  | button | Show more | screen |  |

## Home

`web/src/Home.tsx`, 4 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 61 | Experiments | text | Find an experiment | narrows | sent with `GET search` |
| 62 | Experiments | button | The zip from Export on an experiment page. It never replaces an experiment that is here. | acts | `POST experiments/restore` |
| 63 | Experiments | file | Choose the zip of an experiment | acts | `POST experiments/restore` |
| 75 | Experiments | button | How this lab works | moves: openHelp |  |

## Import

`web/src/Import.tsx`, 25 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 34 | Match | choice | Question / Right answer / Background / Topic / Choices / Also right | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 39 | Match the columns of … | choice | Part of the set | acts | `POST imports/look`<br>sent with `POST experiments/{key}/imports`<br>`POST imports/try` |
| 40 | Match the columns of … | choice | It becomes | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 41 | Match the columns of … | choice | Purpose of the set | fills in | sent with `POST experiments/{key}/imports` |
| 42 | Match the columns of … | text | How many rows | fills in | sent with `POST experiments/{key}/imports` |
| 44 | Fine settings | long text | Question in your own words | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 45 | Fine settings | text | Use only what follows | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 45 | Fine settings | text | If there is no answer | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 45 | Fine settings | text | Shortest question | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 46 | Fine settings | long text | Instructions for the model | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 46 | Fine settings | choice | An answer is right when | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 47 | Fine settings | list | Allowed answers | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/look`<br>`POST imports/try` |
| 51 | What the first rows become | button | Take / these rows | acts | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>`POST experiments/{key}/imports` |
| 51 | What the first rows become | button | Cancel | screen |  |
| 60 | PublicSet | choice | Public set | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/try` |
| 60 | PublicSet | text | Name on Hugging Face | fills in | sent with `POST experiments/{key}/imports`<br>`POST imports/try` |
| 62 | PublicSet | button | Look at it | screen |  |
| 69 | Marking | button | How it is marked | screen |  |
| 70 | How is marked | switch | Mark these answers the way this file says, not the way this experiment does | screen |  |
| 71 | How is marked | long text | Instructions of this set | screen |  |
| 71 | How is marked | choice | Marking of this set | screen |  |
| 71 | How is marked | list | Allowed answers | screen |  |
| 71 | How is marked | text | The answer that matters most | screen |  |
| 72 | How is marked | button | Save | acts | `PATCH experiments/{key}/files/{rid}` |
| 83 | What is in the data How much there is, how long it is, and which answers and top | button | / Show | reads | `GET experiments/{key}/explore` |

## Insight

`web/src/Insight.tsx`, 2 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 42 | Experts Every layer holds small networks, and a router picks a few of them for e | button | Measure again / Measure them | moves: openPipeline |  |
| 42 | Experts Every layer holds small networks, and a router picks a few of them for e | button | Remove unused ones | moves: openPipeline |  |

## Library

`web/src/Library.tsx`, 36 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 54 | Library | button | Try again | reads | `GET library`<br>`GET library/inbox` |
| 60 | Library | button | Add your own | screen |  |
| 62 | Library | tab | (named by the data) | screen |  |
| 65 | Library | tab | Measures | screen |  |
| 65 | Library | tab | Tools and benchmarks | screen |  |
| 65 | Library | tab | Model families | screen |  |
| 65 | Library | tab | Inbox (…) | screen |  |
| 65 | Library | tab | Upkeep | screen |  |
| 78 | Tools | text | Find a tool | screen |  |
| 78 | Tools | choice | For | screen |  |
| 79 | Tools | choice | Tool status | screen |  |
| 81 | Tools | link | (named by the data) | screen |  |
| 115 | DraftRow | button | Correct / Look and save | screen |  |
| 121 | Raw material Links, ideas, papers and notes. They wait here until someone turns  | button | Add | screen |  |
| 121 | Raw material Links, ideas, papers and notes. They wait here until someone turns  | button | Connect an assistant | moves: openSettings |  |
| 121 | Raw material Links, ideas, papers and notes. They wait here until someone turns  | button | Copy the task for your code editor | screen |  |
| 128 | Raw | link | (named by the data) | screen |  |
| 130 | Show the text ( characters) | long text | Answer of the AI | fills in | sent with `POST library/inbox/{item}/answer` |
| 130 | Show the text ( characters) | button | Check this answer | acts | `GET library`<br>`GET library/inbox`<br>`POST library/inbox/{item}/answer` |
| 131 | Show the text ( characters) | button | Sends this text to … · … / Sends this text to  | acts | `GET library`<br>`GET library/inbox`<br>`POST library/inbox/{item}/draft` |
| 131 | Show the text ( characters) | button | Copy for another AI | screen |  |
| 131 | Show the text ( characters) | button | Paste an answer | screen |  |
| 131 | Show the text ( characters) | button | Not useful | acts | `GET library`<br>`GET library/inbox`<br>`PATCH library/inbox/{item}` |
| 143 | ( ) Cards the lab cannot use as they stand: something they name does not exist,  | button | (named by the data) | screen |  |
| 153 | Tab | tab | (named by the data) | screen |  |
| 157 | Add to the library | long text | Text | fills in | sent with `POST library/inbox` |
| 157 | Add to the library | text | Link | fills in | sent with `POST library/inbox` |
| 157 | Add to the library | text | Title | fills in | sent with `POST library/inbox` |
| 158 | Add to the library | button | Put into the inbox | acts | `GET library`<br>`GET library/inbox`<br>`POST library/inbox` |
| 158 | Add to the library | file | (named by the data) | acts | `GET library`<br>`GET library/inbox`<br>`POST library/import`<br>`POST library/inbox/file`<br>sent with `DELETE library/cards/{kind}/{ident}`<br>`GET catalogue/{ident}`<br>`GET experiments/{key}`<br>`GET library/cards/{kind}/{ident}`<br>`GET library/plan`<br>`POST library/cards` and 2 more |
| 159 | Add to the library | file | (named by the data) | acts | `GET library`<br>`GET library/inbox`<br>`POST library/import`<br>`POST library/inbox/file`<br>sent with `DELETE library/cards/{kind}/{ident}`<br>`GET catalogue/{ident}`<br>`GET experiments/{key}`<br>`GET library/cards/{kind}/{ident}`<br>`GET library/plan`<br>`POST library/cards` and 2 more |
| 160 | Add to the library | button | Bring these in | acts | `GET library`<br>`GET library/inbox`<br>`POST library/import`<br>`POST library/inbox/file` |
| 161 | Add to the library | button | Copy the instructions | screen |  |
| 161 | Add to the library | long text | Answer | fills in | sent with `POST library/check` |
| 161 | Add to the library | button | Check this answer | acts | `POST library/check` |
| 162 | Add to the library | button | (named by the data) | reads | `GET library/templates/{kind}` |

## LibraryUse

`web/src/LibraryUse.tsx`, 29 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 33 | What do you want to reach? | button | (named by the data) | screen |  |
| 34 | What do you want to reach? | text | Find a method | screen |  |
| 35 | What do you want to reach? | choice | Model | narrows | sent with `GET library`<br>`GET library/inbox` |
| 36 | What do you want to reach? | choice | Show | screen |  |
| 38 | What do you want to reach? | button | Show every method | screen |  |
| 38 | What do you want to reach? | button | Look it up | screen |  |
| 39 | What do you want to reach? | button | (named by the data) | screen |  |
| 67 | MethodPage | button | Back to the library | screen |  |
| 68 | MethodPage | button | See it in the experiment | moves: go |  |
| 68 | MethodPage | button | Try it in Chat | moves: go |  |
| 70 | Use it | choice | Use it on which model | fills in | sent with `GET experiments/{key}`<br>`GET library/plan`<br>`POST library/use` |
| 72 | Use it | button | Read about it in the reference book | screen |  |
| 72 | Use it | button | Open it in | moves: go |  |
| 72 | Use it | button | Add to | acts | `GET experiments/{key}`<br>`POST library/use` |
| 72 | Use it | button | Open an experiment first | moves: go |  |
| 73 | Use it | button | Open in Pipelines | moves: openPipeline |  |
| 73 | Use it | button | Open an experiment first | moves: go |  |
| 74 | Use it | button | Open Chat | moves: go |  |
| 77 | It adds this text to the prompt | button | Its setting / Its … settings , explained | screen |  |
| 78 | It adds this text to the prompt | button | Read more: example, cost, when not to use it | screen |  |
| 78 | It adds this text to the prompt | link | (named by the data) | screen |  |
| 79 | What it needs | button | Open the Data tab | moves: go |  |
| 83 | A fair test, step by step A method can only be said to have helped if the same q | choice | On which model | fills in | sent with `GET experiments/{key}`<br>`GET library/plan`<br>`POST library/use` |
| 85 | A fair test, step by step A method can only be said to have helped if the same q | button | Go to the tests | moves: go |  |
| 87 | Results so far | button | (named by the data) | screen |  |
| 89 | The card itself | button | Edit the card | reads | `GET library/cards/{kind}/{ident}` |
| 89 | The card itself | button | Copy the card as text | screen |  |
| 89 | The card itself | button | Remove the card | screen |  |
| 93 | , in the reference book | button | Remove (the answer to: Remove the card of …?) | acts | `DELETE library/cards/{kind}/{ident}`<br>`GET library`<br>`GET library/inbox` |

## Markdown

`web/src/Markdown.tsx`, 2 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 16 |  | link | (named by the data) | screen |  |
| 22 |  | button | (named by the data) | screen |  |

## Measures

`web/src/Measures.tsx`, 5 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 165 | The scorecard of this experiment One list of measurements, used by every stage.  | button | Change what is measured / Choose what is measured | screen |  |
| 182 | Every measurement so far Each line of this experiment's scorecard, against every | button | Showing only what has a number / Showing every measure | screen |  |
| 184 | Every measurement so far Each line of this experiment's scorecard, against every | button | Copy the table | screen |  |
| 185 | Every measurement so far Each line of this experiment's scorecard, against every | button | Copy for a report (CSV) | screen |  |
| 195 | Every measurement so far Each line of this experiment's scorecard, against every | button | Go to Stages | screen |  |

## Methods

`web/src/Methods.tsx`, 11 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 61 | Book | choice | (named by the data) | narrows | sent with `GET catalogue` |
| 70 | Look up a method | text | Search every method | narrows | sent with `GET catalogue` |
| 70 | Look up a method | button | Clear the search | screen |  |
| 72 | Look up a method | switch | (named by the data) | narrows | sent with `GET catalogue` |
| 72 | Look up a method | button | Clear the filters | screen |  |
| 76 | Look up a method | button | Runs in this lab Only measures / Changes the model itself / Works around the model | screen |  |
| 78 | Look up a method | button | Use it: open the card | screen |  |
| 78 | Look up a method | button | Build it in | screen |  |
| 80 | Look up a method | button | Show more. are left | screen |  |
| 85 | Build in ? | button | Cancel | screen |  |
| 85 | Build in ? | button | Building… / Build it | acts: go | `POST experiments/{key}/designs` |

## Models

`web/src/Models.tsx`, 35 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 24 | Models | button | Open | screen |  |
| 24 | Models | button | Use in Chat | moves: go |  |
| 24 | Models | button | Add to | acts | `PATCH experiments/{key}` |
| 26 | Models | button | Unload | acts | `LIVE ws` |
| 27 | Models | tab | In this experiment | screen |  |
| 27 | Models | tab | Originals on this computer | screen |  |
| 27 | Models | tab | Download | screen |  |
| 27 | Models | tab | Folders | screen |  |
| 45 | Known to the lab, not downloaded | button | Download | acts | `GET jobs`<br>`POST jobs` |
| 47 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | text | Search models | narrows | `GET hub/search` |
| 47 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | button | Working… / Search | reads | `GET hub/search` |
| 47 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | button | Open this one | reads | `GET hub/details` |
| 48 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | text | Folder name | narrows | sent with `GET hub/details` |
| 48 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | button | Download | acts | `GET jobs`<br>`POST jobs` |
| 48 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | button | Cancel | screen |  |
| 49 | Find a model on Hugging Face Searching sends your words to huggingface.co. Only  | button | Look closer | reads | `GET hub/details` |
| 51 | By hand or with an agent | button | (named by the data) | screen |  |
| 62 | ModelPage | button | All models | screen |  |
| 64 | ModelPage | button | Open in the Visualizer | moves: visualize |  |
| 65 | ModelPage | tab | Layers and sizes | screen |  |
| 65 | ModelPage | tab | Graph viewer | screen |  |
| 65 | ModelPage | tab | Experts | screen |  |
| 65 | ModelPage | tab | Checks | screen |  |
| 65 | ModelPage | tab | Optimizations | screen |  |
| 65 | ModelPage | tab | Documents | screen |  |
| 65 | ModelPage | tab | Place and protection | screen |  |
| 65 | ModelPage | tab | Notes | screen |  |
| 67 | Layers | button | Hide / Tensors | screen |  |
| 81 | Notes What you write here travels with the model: into every report it appears i | text | Name | fills in | sent with `PUT models/{model}/notes` |
| 82 | Notes What you write here travels with the model: into every report it appears i | list | Tags, separated by commas | fills in | sent with `PUT models/{model}/notes` |
| 82 | Notes What you write here travels with the model: into every report it appears i | text | Note | fills in | sent with `PUT models/{model}/notes` |
| 82 | Settings it was made with | button | Saved / Save | acts | `PUT models/{model}/notes` |
| 91 | Graph viewer Opens the file in Netron, a free viewer that runs on this computer. | button | Make one | moves: openPipeline |  |
| 92 | Graph viewer Opens the file in Netron, a free viewer that runs on this computer. | button | Graph · / · | acts | `POST viewer` |
| 93 | Graph viewer Opens the file in Netron, a free viewer that runs on this computer. | link | Open in a new tab | screen |  |

## Nodes

`web/src/Nodes.tsx`, 1 control

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 20 |  | button | Look inside layer … | reads (by hand) | `GET models/{model}/layers/{index}/units` |

## Panels

`web/src/Panels.tsx`, 15 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 41 | In your trace What this layer did to the one prompt you followed on this page, r | button | Look inside: parts, heads and channels | screen |  |
| 52 | Before and after Calculated from the sizes in the model's files. These numbers a | slider | Length of the conversation | fills in | sent with `POST models/{model}/design` |
| 54 | What to expect What this design is likely to cost you, worked out from the sizes | link | (named by the data) | screen |  |
| 55 | As text The same design for a terminal, for the pipeline form, or for an agent. | button | (named by the data) | screen |  |
| 76 | Measure | choice | Precision while measuring | fills in | sent with `LIVE ws` |
| 77 | Use your own texts (recommended) | long text | Your texts | fills in | sent with `LIVE ws` |
| 78 | Use your own texts (recommended) | button | Stop | acts | `LIVE ws (stop)` |
| 80 | 1. Which layers matter? The lab skips one part at a time and compares the next w | choice | What to try | fills in | sent with `LIVE ws` |
| 80 | 1. Which layers matter? The lab skips one part at a time and compares the next w | button | Try each one | acts | `GET models/{model}/scans`<br>`GET studies`<br>`LIVE ws` |
| 81 | 1. Which layers matter? The lab skips one part at a time and compares the next w | button | Pick the safest | screen |  |
| 81 | 1. Which layers matter? The lab skips one part at a time and compares the next w | text | How many | screen |  |
| 82 | 2. What does your design do? Measures the model with exactly the parts you have  | button | Layers of another model can be measured after the model is built / Change something first | acts | `GET models/{model}/scans`<br>`GET studies`<br>`LIVE ws` |
| 85 | 3. Follow one prompt Shows how much each layer changes the text, and which next  | text | Prompt to follow | fills in | sent with `LIVE ws` |
| 85 | 3. Follow one prompt Shows how much each layer changes the text, and which next  | button | Trace | acts | `GET models/{model}/scans`<br>`GET studies`<br>`LIVE ws` |
| 87 | Earlier measurements ( ) | button | Every … in turn / / … off · · your texts / general texts | reads | `GET models/{model}/scans` |

## Picker

`web/src/Picker.tsx`, 7 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 17 | ModelMenu | button | Add or remove | moves: go |  |
| 21 | Search_ | text | Find a model | screen |  |
| 25 | Choices | button | Not on this computer / This file cannot be used here | moves: go, load, visualize |  |
| 36 | SourceMenu | button | Original models the shared base models | screen |  |
| 37 | SourceMenu | button | (named by the data) | screen |  |
| 48 | Which model do you want to talk to? / Which model do you want to open? | button | Load another model | moves: go |  |
| 48 | Which model do you want to talk to? / Which model do you want to open? | button | Cancel | moves: go |  |

## PipelineManual

`web/src/PipelineManual.tsx`, 3 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 13 | Chapter | button | (named by the data) | screen |  |
| 24 | Explained | button | Close | screen |  |
| 31 | HowItWorks | button | (named by the data) | screen |  |

## PipelineSetup

`web/src/PipelineSetup.tsx`, 25 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 33 | Setting | switch | (named by the data) | fills in | sent with `GET models/{model}/optimizations`<br>`POST jobs`<br>`POST pipelines/review` |
| 104 | Setup | button | (named by the data) | screen |  |
| 111 | Setup | button | Choose: … | screen |  |
| 111 | Setup | button | How it works: … | screen |  |
| 116 | How do you want to do it? | one of a few | How do you want to do it? | fills in | sent with `DELETE experiments/{key}/configs/{pipeline}/{name}`<br>`GET experiments/{key}/configs`<br>`GET models/{model}/optimizations`<br>`POST cloud/plan`<br>`POST experiments/{key}/configs`<br>`POST jobs` and 1 more |
| 123 | Starting points | button | (named by the data) | screen |  |
| 123 | Starting points | button | Saved by you | screen |  |
| 123 | Starting points | button | Delete … | screen |  |
| 131 | Try several values of one setting | choice | Setting to vary | fills in | sent with `POST cloud/plan`<br>`POST jobs`<br>`POST pipelines/review` |
| 132 | Try several values of one setting | text | Values to try | fills in | sent with `POST cloud/plan`<br>`POST jobs`<br>`POST pipelines/review` |
| 133 | All settings as text (JSON), for experts and agents | long text | Settings as JSON | fills in | sent with `DELETE experiments/{key}/configs/{pipeline}/{name}`<br>`GET experiments/{key}/configs`<br>`GET models/{model}/optimizations`<br>`POST experiments/{key}/configs`<br>`POST jobs`<br>`POST pipelines/review` |
| 133 | All settings as text (JSON), for experts and agents | button | Copy | screen |  |
| 134 | Save these settings for another time | text | Name for these settings | fills in | sent with `DELETE experiments/{key}/configs/{pipeline}/{name}`<br>`GET experiments/{key}/configs`<br>`GET uploads/{token}/{file}`<br>`POST cloud/plan`<br>`POST experiments/{key}/configs`<br>`POST jobs` and 1 more |
| 134 | Save these settings for another time | button | Save settings | acts | `GET experiments/{key}/configs`<br>`POST experiments/{key}/configs` |
| 137 | Setup | text | Name of the result | fills in | sent with `GET models/{model}/optimizations`<br>`POST jobs`<br>`POST pipelines/review` |
| 138 | Setup | button | Use the proposed name again | screen |  |
| 140 | Setup | long text | Why are you making this? | fills in | sent with `GET models/{model}/optimizations`<br>`POST jobs`<br>`POST pipelines/review` |
| 147 | The same as a command for the terminal | button | (named by the data) | screen |  |
| 149 | The same as a command for the terminal | button | Start … runs / Start | acts | `GET jobs`<br>`POST jobs` |
| 149 | The same as a command for the terminal | button | Run it on a rented computer | screen |  |
| 150 | The same as a command for the terminal | button | Rent a computer for one run | moves: openSettings |  |
| 155 | Setup | button | / . / Done / You are here / Later | screen |  |
| 159 | . / | button | Choose other work / Back | screen |  |
| 159 | . / | button | Continue | screen |  |
| 161 | . / | button | Delete (the answer to: Delete the saved settings …?) | acts | `DELETE experiments/{key}/configs/{pipeline}/{name}` |

## PipelineWork

`web/src/PipelineWork.tsx`, 11 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 33 | What the program wrote | button | Close | screen |  |
| 49 | Card | button | Work on this model | screen |  |
| 49 | Card | button | See what changed | moves: visualize |  |
| 49 | Card | button | Ask it something | moves: go |  |
| 50 | Card | button | Ask it with the add-on | moves: go |  |
| 50 | Card | button | Build the add-on into the model | moves: openPipeline |  |
| 51 | Card | button | Stop | screen |  |
| 52 | Card | button | Start again | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`GET tests`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 53 | Card | button | Steps, settings and log | screen |  |
| 55 | Card | button | Stop it (the answer to: Stop this work?) | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`GET tests`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 61 | Nothing has been started yet | button | Set something up | screen |  |

## Pipelines

`web/src/Pipelines.tsx`, 6 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 41 | Pipelines | button | Try again | reads | `GET jobs` |
| 44 | This experiment has no model on this computer yet | button | Get a model | moves: go |  |
| 45 | This experiment has no model on this computer yet | choice | Model you are working on | fills in | sent with `GET models/{model}/optimizations`<br>`POST jobs`<br>`POST pipelines/review` |
| 47 | This experiment has no model on this computer yet | button | Look inside it | moves: visualize |  |
| 47 | This experiment has no model on this computer yet | button | Ask it something | moves: go |  |
| 49 | This experiment has no model on this computer yet | tab | active | screen |  |

## Preview

`web/src/Preview.tsx`, 3 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 26 | Preview | choice | Practice questions | narrows | sent with `GET experiments/{key}/trial/{rid}` |
| 34 | Question of | button | Previous | screen |  |
| 34 | Question of | button | Next | screen |  |

## Reader

`web/src/Reader.tsx`, 8 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 69 | Reader | button | Copy text | screen |  |
| 70 | Reader | button | Download | screen |  |
| 70 | Reader | link | Download | screen |  |
| 71 | Reader | button | Edit | screen |  |
| 71 | Reader | button | Save | reads | `GET experiments/{key}/files/{rid}` |
| 71 | Reader | button | Discard | screen |  |
| 75 | Reader | long text | Edit file | narrows | sent with `GET experiments/{key}/files/{rid}` |
| 96 | DocumentGrid | button | Read … | screen |  |

## Scorecard

`web/src/Scorecard.tsx`, 11 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 81 | Scorecard | button | Propose a scorecard | screen |  |
| 82 | Without a name | text | Name | fills in | sent with `PATCH experiments/{key}` |
| 83 | Without a name | choice | What it is for | fills in | sent with `PATCH experiments/{key}` |
| 84 | Without a name | text | Good enough: at most (…) / Good enough: at least (…) | fills in | sent with `PATCH experiments/{key}` |
| 85 | Without a name | text | In plain words | fills in | sent with `PATCH experiments/{key}` |
| 95 | What this number means written / not written yet | long text | … for … / … for this measure | fills in | sent with `PATCH experiments/{key}` |
| 98 | What this number means written / not written yet | button | Remove | screen |  |
| 99 | What this number means written / not written yet | choice | Another measurement | screen |  |
| 99 | What this number means written / not written yet | button | Add it | screen |  |
| 102 | What this number means written / not written yet | button | Save the scorecard | acts | `PATCH experiments/{key}` |
| 102 | What this number means written / not written yet | button | Cancel | screen |  |

## Scoring

`web/src/Scoring.tsx`, 21 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 42 | Did work? The targets come from a card in the library. They were written before  | choice | Method to judge … by | fills in | sent with `GET tests/verdict`<br>`POST tests/verdict` |
| 47 | Did work? The targets come from a card in the library. They were written before  | button | Write this on the library card | acts | `POST tests/verdict` |
| 85 | Marks by a judge For what code cannot see, such as the same meaning in other wor | choice | Quality to judge | fills in | sent with `GET tests/{run}/judge/{rubric}`<br>`GET tests/{run}/judge/{rubric}/sheet`<br>`POST tests/{run}/judge/{rubric}`<br>`POST tests/{run}/judge/{rubric}/marks`<br>`PUT tests/{run}/grade` |
| 89 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Stop | screen (by hand) |  |
| 90 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Judge with | acts | `GET tests/{run}`<br>`POST tests/{run}/judge/{rubric}` |
| 90 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Connect an assistant | moves: openSettings |  |
| 90 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Copy for another AI | screen |  |
| 90 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Paste its marks | screen |  |
| 92 | Marks by a judge For what code cannot see, such as the same meaning in other wor | text | Which AI gave these marks? | fills in | sent with `POST tests/{run}/judge/{rubric}/marks` |
| 92 | Marks by a judge For what code cannot see, such as the same meaning in other wor | long text | Marks | fills in | sent with `POST tests/{run}/judge/{rubric}/marks` |
| 92 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Save these marks | acts | `GET tests/{run}`<br>`POST tests/{run}/judge/{rubric}/marks` |
| 93 | Marks by a judge For what code cannot see, such as the same meaning in other wor | button | Send and judge (the answer to: Send … to …?) | acts | `GET tests/{run}`<br>`POST tests/{run}/judge/{rubric}` |
| 108 | Take the questions along | choice | Question set to take along | fills in | sent with `POST experiments/{key}/answers/{rid}` |
| 109 | Take the questions along | button | Download the questions | screen |  |
| 109 | Take the questions along | link | Download the questions | reads | `GET experiments/{key}/answers/{rid}` |
| 112 | Bring the answers back | text | Name of the model that answered | fills in | sent with `POST experiments/{key}/answers/{rid}` |
| 113 | Bring the answers back | switch | (named by the data) | fills in | sent with `POST experiments/{key}/answers/{rid}` |
| 114 | Bring the answers back | button | Bring back the answers | acts | `GET jobs`<br>`GET tests`<br>`POST experiments/{key}/answers/{rid}` |
| 115 | Bring the answers back | file | Choose the file with the answers | acts | `GET jobs`<br>`GET tests`<br>`POST experiments/{key}/answers/{rid}`<br>sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 132 | Is it worth it? Right answers against the size of the model. High and far left i | choice | Compare with | screen |  |
| 146 | Progress Every test on the same questions, oldest first. The dot is the share of | choice | Question set shown | screen |  |

## Scripts

`web/src/Scripts.tsx`, 10 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 77 | This experiment's own code Scripts that belong to this experiment and to nothing | button | Copy the folder | screen |  |
| 83 | This experiment's own code Scripts that belong to this experiment and to nothing | button | No sentence at the top of this file saying what it is for. · changed | reads | `GET experiments/{key}/scripts/{name}` |
| 86 | This experiment's own code Scripts that belong to this experiment and to nothing | button | Running… / Run it | acts | `GET experiments/{key}/scripts`<br>`POST experiments/{key}/scripts/{name}/run` |
| 87 | This experiment's own code Scripts that belong to this experiment and to nothing | button | Look at it | reads | `GET experiments/{key}/scripts/{name}` |
| 88 | This experiment's own code Scripts that belong to this experiment and to nothing | button | Remove … | screen |  |
| 93 | This experiment's own code Scripts that belong to this experiment and to nothing | text | Arguments | fills in | sent with `POST experiments/{key}/scripts/{name}/run` |
| 115 | Files read again afterwards | button | Run it again | acts | `GET experiments/{key}/scripts`<br>`POST experiments/{key}/scripts/{name}/run` |
| 118 | Files read again afterwards | button | Remove (the answer to: Remove …?) | acts | `DELETE experiments/{key}/scripts/{name}`<br>`GET experiments/{key}/scripts` |
| 128 | DropCode | button | Drop more code here, or choose it / Drop a Python file here, or choose one Files ending in | acts | `GET experiments/{key}/scripts`<br>`PUT experiments/{key}/scripts/{name}` |
| 136 | DropCode | file | Choose Python files to add to this experiment | acts | `GET experiments/{key}/scripts`<br>`PUT experiments/{key}/scripts/{name}`<br>sent with `DELETE experiments/{key}/scripts/{name}`<br>`GET experiments/{key}/scripts/{name}`<br>`POST experiments/{key}/scripts/{name}/run` |

## Services

`web/src/Services.tsx`, 19 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 54 | Card | button | Take out: … / Take out: Apply the changes of the drawing / Take out: Prune: remove weak channels / Take out: F | screen |  |
| 67 | Services | button | (named by the data) | moves: load |  |
| 67 | Services | button | New experiment | moves: create |  |
| 86 | Services | text | Share to remove, in percent | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 87 | Services | choice | None, by size only | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 90 | Services | switch | (named by the data) | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 91 | Services | switch | (named by the data) | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 93 | Services | choice | QLoRA LoRA DoRA | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 94 | Services | choice | Choose… / None in this experiment | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 94 | Services | text | Passes over the data | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 95 | Services | switch | (named by the data) | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 97 | Services | choice | 4-bit NF4 8-bit | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 98 | Services | text | Most important layers to protect | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 100 | Services | choice | Choose… | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 101 | Services | text | Reason | fills in | sent with `GET models/{model}/cut`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 104 | Services | button | Add a step, or change something in the drawing first / Write down why you are making this / Choose training ex | acts | `GET jobs`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 104 | Services | button | Check only | acts | `GET jobs`<br>`PATCH experiments/{key}`<br>`POST jobs`<br>`POST jobs/check` |
| 104 | Services | button | Every setting | moves: openPipeline |  |
| 105 | Services | button | (named by the data) | screen |  |

## Settings

`web/src/Settings.tsx`, 24 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 23 | Settings | tab | (named by the data) | screen |  |
| 27 | Settings | button | (named by the data) | screen |  |
| 31 | Settings | button | Refresh | acts: load | `POST refresh` |
| 32 | Settings | button | Reset | acts: load | `POST reset` |
| 46 | KeyRing | choice | Service | fills in | sent with `POST keys` |
| 47 | KeyRing | text | Key | fills in | sent with `POST keys` |
| 47 | KeyRing | text | Name of the key | fills in | sent with `POST keys` |
| 48 | KeyRing | text | Address of the service | fills in | sent with `POST keys` |
| 48 | KeyRing | button | Save key | acts | `GET assistant`<br>`POST keys` |
| 50 | KeyRing | button | Use first | acts | `GET assistant`<br>`PATCH keys/{ident}` |
| 50 | KeyRing | button | Remove … | screen |  |
| 51 | KeyRing | button | Remove (the answer to: Remove …?) | acts | `DELETE keys/{ident}`<br>`GET assistant` |
| 63 | Connect | switch | (named by the data) | acts | `DELETE assistant`<br>sent with `POST assistant`<br>`POST assistant/models` |
| 64 | Connect | button | Disconnect | acts | `DELETE assistant` |
| 65 | Connect | button | Connect again | acts | `POST assistant` |
| 65 | Connect | choice | Assistant | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 66 | Connect | text | API key | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 67 | Connect | text | Address | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 68 | Connect | choice | Choose… | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 68 | Connect | choice | Model | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 68 | Connect | text | Model | fills in | sent with `POST assistant`<br>`POST assistant/models` |
| 69 | Connect | button | Working… / Connect | acts | `POST assistant` |
| 69 | Connect | button | Show models | acts | `POST assistant/models` |
| 69 | Connect | button | Manage keys | screen |  |

## StageCapabilities

`web/src/StageCapabilities.tsx`, 6 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 19 | StageCapabilities | button | …. Runs on … / Its method is missing . Also trained | screen |  |
| 20 | StageCapabilities | button | Remove … from this stage | screen |  |
| 20 | StageCapabilities | button | Put … into this stage | screen |  |
| 25 | StageCapabilities | button | Add a capability | screen |  |
| 30 | Used in this stage | button | Take it out | screen |  |
| 33 | Used in this stage | button | Use this training | screen |  |

## Stages

`web/src/Stages.tsx`, 61 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 57 | Stages An experiment is done in stages. Each one starts from a model, changes so | button | Open the stages / Plan the first stage | screen |  |
| 58 | Stages An experiment is done in stages. Each one starts from a model, changes so | button | (named by the data) | screen |  |
| 74 | StagesTab | button | Try again | reads (by hand) | `GET experiments/{key}/stages` |
| 80 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Add stage | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages` |
| 81 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Add stage 1 | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages` |
| 82 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | No objective written yet. Open this stage and say what it is for. / Step … of …: …. … / Ev | screen |  |
| 89 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Move … up | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages/{ident}/move` |
| 89 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Move … down | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages/{ident}/move` |
| 90 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Copy … | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages` |
| 90 | Stages of this experiment An experiment is done in steps, in order. A stage says | button | Remove … | screen |  |
| 97 | What every stage measures One list of measurements, used by every stage, which i | button | Open Measurements to change it / Open Measurements to set it up | screen |  |
| 99 | What every stage measures One list of measurements, used by every stage, which i | button | Remove the stage (the answer to: Remove the stage …?) | acts | `DELETE experiments/{key}/stages/{ident}`<br>`GET experiments/{key}` |
| 129 | Notes about this stage Every note written about this stage, wherever it was writ | text | A note about this stage | acts | `GET experiments/{key}/notes`<br>`POST experiments/{key}/notes` |
| 131 | Notes about this stage Every note written about this stage, wherever it was writ | button | Add a note | acts | `GET experiments/{key}/notes`<br>`POST experiments/{key}/notes` |
| 156 | What came of this stage Everything this stage has produced, worked out from the  | button | See these numbers beside every other run | screen |  |
| 170 | StagePage | button | All stages | screen |  |
| 170 | StagePage | button | Previous stage | screen |  |
| 170 | StagePage | button | Next stage | screen |  |
| 174 | StagePage | button | / . Filled in / Open | screen |  |
| 177 | . | button | Back | screen |  |
| 177 | . | button | Undo | screen |  |
| 178 | . | button | Save and continue / Continue | acts | `PATCH experiments/{key}/stages/{ident}` |
| 181 | . | button | Leave without saving (the answer to: Leave without saving?) | screen (by hand) |  |
| 194 | Lines | button | Add one | screen |  |
| 199 | Lines | text | In a few words | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 200 | Lines | long text | What it means for this stage | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 201 | Lines | button | Delete … / Delete this line | screen |  |
| 214 | Purpose | text | Name of this stage | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 216 | Purpose | choice | Which earlier stage is its result read against? | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 222 | Purpose | long text | What do you want to know by the end of this stage? | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 226 | Fill this in from a common kind of stage | button | (named by the data) | screen |  |
| 249 | Start | tick box | (named by the data) | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 256 | Start | button | Open the models | screen |  |
| 266 | Start | button | Give this experiment other models | screen |  |
| 279 | Is the model itself changed? | one of a few | Is the model itself changed? | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 287 | What is done, in this order | button | Do … earlier | screen |  |
| 287 | What is done, in this order | button | Do … later | screen |  |
| 287 | What is done, in this order | button | Remove … | screen |  |
| 290 | More settings ( ). The normal values are filled in | text | Why you do this (needed) / Why you do this | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 291 | More settings ( ). The normal values are filled in | button | Add another step / Choose what is done | screen |  |
| 297 | What is put around the model | switch | Put capabilities around the model in this stage | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 302 | What is put around the model | choice | Full quality (16 bit) Half the memory (8 bit) A quarter of the memory (4 bit) | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 304 | Teach it something / Make it smaller or remove parts | button | Not possible with …. … / | screen |  |
| 329 | Questions | one of a few | Questions to work with / The final test | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 337 | Questions | button | Open the data of this experiment | screen |  |
| 342 | Questions | long text | Anything extra said to the model in this stage only | fills in | sent with `PATCH experiments/{key}/stages/{ident}` |
| 346 | What is measured | button | Change what is measured / Choose what is measured | screen |  |
| 361 | Run | button | / Show what would happen | reads | `GET experiments/{key}/stages/{ident}/plan/{action}` |
| 368 | Before you start this | button | / Start now | acts | `POST experiments/{key}/stages/{ident}/start/{action}` |
| 368 | Before you start this | button | Close / Not now | screen |  |
| 389 | What has been tried here One line for each go at this stage, whether it worked o | button | Write one down | screen |  |
| 392 | What has been tried here One line for each go at this stage, whether it worked o | text | What are you trying | fills in | sent with `DELETE experiments/{key}/stages/{ident}/tried/{attempt}`<br>`PATCH experiments/{key}/stages/{ident}/tried/{attempt}`<br>`POST experiments/{key}/stages/{ident}/tried` |
| 394 | What has been tried here One line for each go at this stage, whether it worked o | button | Add it | acts | `POST experiments/{key}/stages/{ident}/tried` |
| 396 | What has been tried here One line for each go at this stage, whether it worked o | button | Cancel | screen |  |
| 406 | What has been tried here One line for each go at this stage, whether it worked o | text | What … found | acts | `PATCH experiments/{key}/stages/{ident}/tried/{attempt}` |
| 408 | What has been tried here One line for each go at this stage, whether it worked o | choice | How … ended | acts | `PATCH experiments/{key}/stages/{ident}/tried/{attempt}` |
| 411 | What has been tried here One line for each go at this stage, whether it worked o | button | Remove … | acts | `DELETE experiments/{key}/stages/{ident}/tried/{attempt}` |
| 423 | Result | long text | What did you learn? | screen |  |
| 423 | Result | long text | What did not work? | screen |  |
| 424 | Result | button | Reopen this stage | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages/{ident}/finish`<br>`POST experiments/{key}/stages/{ident}/reopen` |
| 424 | Result | button | Finish this stage | acts | `GET experiments/{key}`<br>`POST experiments/{key}/stages/{ident}/finish`<br>`POST experiments/{key}/stages/{ident}/reopen` |

## TestCompare

`web/src/TestCompare.tsx`, 10 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 54 | Compare | button | Set up a test | moves: go |  |
| 57 | Compare | choice | A, the reference | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 58 | Compare | choice | …, compared with A | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 58 | Compare | button | Remove … | screen |  |
| 59 | Compare | button | Add another test | screen |  |
| 60 | The result What changed between the two runs, measure by measure, with the uncer | button | Save in the experiment | acts | `POST experiments/{key}/files` |
| 60 | The result What changed between the two runs, measure by measure, with the uncer | button | Copy the report | screen |  |
| 60 | The result What changed between the two runs, measure by measure, with the uncer | button | Print or save as PDF | screen |  |
| 61 | / Nothing added | button | Open this test | screen |  |
| 66 | Question by question Every question both runs were asked, with what each answere | choice | Which questions to show | screen |  |

## TestDetail

`web/src/TestDetail.tsx`, 27 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 48 | Show all answers | text | Your name for grading | fills in | sent with `PUT tests/{run}/grade` |
| 48 | Show all answers | button | Mark as right / It passes | acts | `PUT tests/{run}/grade` |
| 48 | Show all answers | button | Mark as wrong / It fails | acts | `PUT tests/{run}/grade` |
| 48 | Show all answers | button | Take my mark back | acts | `PUT tests/{run}/grade` |
| 49 | Show all answers | button | Previous question | screen |  |
| 49 | Show all answers | button | Next question | screen |  |
| 49 | Show all answers | button | Close | screen |  |
| 57 | TestDetail | button | All results | reads | `GET jobs`<br>`GET tests` |
| 72 | TestDetail | button | Compare with another test | screen |  |
| 72 | TestDetail | button | Run again | acts | `GET jobs`<br>`GET tests`<br>`POST tests/{run}/again` |
| 72 | TestDetail | button | Rename | screen |  |
| 72 | TestDetail | button | Answers as a table | screen |  |
| 72 | TestDetail | link | Answers as a table | reads | `GET tests/{run}/export` |
| 76 | TestDetail | tab | Score | screen |  |
| 76 | TestDetail | tab | Questions and answers | screen |  |
| 76 | TestDetail | tab | Every measure | screen |  |
| 76 | TestDetail | tab | Marks by a judge | screen |  |
| 76 | TestDetail | tab | How it was made | screen |  |
| 79 | Every question at a glance | button | right | screen |  |
| 79 | Every question at a glance | button | wrong | screen |  |
| 79 | Every question at a glance | button | not marked | screen |  |
| 80 | Every question at a glance | button | Read the wrong answers | screen |  |
| 81 | By topic | button | (named by the data) | screen |  |
| 85 | Questions and answers Every question this test asked, what the model answered, a | choice | Which answers to show | screen |  |
| 85 | Questions and answers Every question this test asked, what the model answered, a | choice | Topic | screen |  |
| 85 | Questions and answers Every question this test asked, what the model answered, a | text | Find in questions and answers | screen |  |
| 86 | Questions and answers Every question this test asked, what the model answered, a | button | / / Said: Right: Why: | screen |  |

## TestManual

`web/src/TestManual.tsx`, 1 control

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 11 | TestManual | button | (named by the data) | screen |  |

## TestPictures

`web/src/TestPictures.tsx`, 3 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 39 | Squares | button | Question ……, …: … | screen |  |
| 47 | Certainty | slider | Number of questions | screen |  |
| 47 | Certainty | slider | Share of the answers that are right, in percent | screen |  |

## TestResults

`web/src/TestResults.tsx`, 15 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 17 | Name this test | text | Name | fills in | sent with `PUT tests/{run}/name` |
| 17 | Name this test | button | Save | acts | `GET jobs`<br>`GET tests`<br>`GET tests/{run}`<br>`PUT tests/{run}/name` |
| 17 | Name this test | button | Cancel | screen |  |
| 31 | No test has been made yet | button | Set up a test | moves: go |  |
| 35 | Chosen for a comparison | button | Take … out | screen |  |
| 35 | Chosen for a comparison | button | Compare / | screen |  |
| 35 | Chosen for a comparison | button | Clear | screen |  |
| 36 | Results | text | Find a test | fills in | sent with `POST tests/{run}/again` |
| 36 | Results | button | All results as a table | screen |  |
| 36 | Results | link | Every test with every measure, one row each. For Excel, a notebook or a database. | reads | `GET tests/export` |
| 41 | Tests are grouped by the questions they asked, because only runs over the same q | button | (named by the data) | screen |  |
| 43 | Tests are grouped by the questions they asked, because only runs over the same q | button | Open | screen |  |
| 43 | Tests are grouped by the questions they asked, because only runs over the same q | button | Chosen / Compare | screen |  |
| 43 | Tests are grouped by the questions they asked, because only runs over the same q | button | Rename … | screen |  |
| 43 | Tests are grouped by the questions they asked, because only runs over the same q | button | Run again: … | acts | `GET jobs`<br>`GET tests`<br>`POST tests/{run}/again` |

## TestSetup

`web/src/TestSetup.tsx`, 25 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 36 | Choose | button | Remove Before the change / Remove After the change / Remove Model …… / Remove The model to test | screen |  |
| 37 | Choose | choice | Before the change: model / After the change: model / Model ……: model / The model to test: model | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 39 | Choose | choice | Before the change: how it is loaded / After the change: how it is loaded / Model ……: how it is loaded / The mo | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 41 | Choose | choice | Before the change: add-on / After the change: add-on / Model ……: add-on / The model to test: add-on | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 55 | The first … questions / The questions | button | Close | screen |  |
| 59 | About | button | Close | screen |  |
| 94 | TestSetup | button | Choose: … | screen |  |
| 94 | TestSetup | button | How it works: … | screen |  |
| 98 | Which combinations do you want to test? | tick box | (named by the data) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 100 | Should the capabilities of this experiment take part? | one of a few | Should the capabilities of this experiment take part? | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 106 | TestSetup | button | Add another model | screen |  |
| 108 | Which programs should answer the same questions? | tick box | (named by the data) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 110 | Which capabilities may be used? of chosen. | tick box | (named by the data) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 115 | Which questions should they answer? | tick box | (named by the data) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 116 | Which questions should they answer? | button | Look at the questions of … | screen |  |
| 119 | TestSetup | text | Name of this test | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 120 | TestSetup | tick box | (named by the data) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 121 | TestSetup | button | Go to the Data tab | moves: go |  |
| 122 | Settings for the answers. The normal values are right for most tests. | text | (named by the data: name) | fills in | sent with `GET tests/{run}`<br>`POST jobs`<br>`POST tests/review`<br>`POST tests/{run}/again`<br>`PUT tests/{run}/grade` |
| 127 | The same as a command for the terminal | button | Copy all | screen |  |
| 128 | The same as a command for the terminal | button | Start | acts | `GET jobs`<br>`GET tests`<br>`POST jobs` |
| 133 | TestSetup | button | / . Done / You are here / Later | screen |  |
| 135 | . | button | Choose something else | screen |  |
| 136 | . | button | Back | screen |  |
| 136 | . | button | Continue | screen |  |

## TestWork

`web/src/TestWork.tsx`, 7 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 44 | Card | button | Stop | screen |  |
| 44 | Card | button | Start again | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`GET tests`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 44 | Card | button | What the program wrote | screen |  |
| 45 | Card | button | Close | screen |  |
| 46 | Card | button | Stop it (the answer to: Stop this test?) | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`GET tests`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 51 | No test is running | button | Set up a test | moves: go |  |
| 51 | No test is running | button | Look at the results | screen |  |

## Tests

`web/src/Tests.tsx`, 4 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 46 | JobRow | button | Stop | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 46 | JobRow | button | Run it once more with the same settings | acts | `DELETE jobs/{job}`<br>`GET jobs`<br>`POST jobs/check`<br>`POST jobs/{job}/again` |
| 46 | JobRow | button | Hide / Log | screen |  |
| 72 | Tests | tab | active | screen |  |

## Tools

`web/src/Tools.tsx`, 7 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 18 | Brief | button | Copy the description | screen |  |
| 18 | Brief | button | Save it as a file | reads | `GET experiments/{key}/brief` |
| 34 | ToolsTab | button | Download the zip | screen |  |
| 34 | ToolsTab | link | Download the zip | reads | `GET experiments/{key}/export` |
| 37 | ToolsTab | button | Open: … | screen |  |
| 45 | Only in this experiment Code written for this experiment and nothing else. No ot | button | Open the capabilities | screen |  |
| 45 | Only in this experiment Code written for this experiment and nothing else. No ot | button | Copy the folder | screen |  |

## Tour

`web/src/Tour.tsx`, 4 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 54 | Tour | button | Close / End the walkthrough | screen |  |
| 54 | Tour | button | Back | screen |  |
| 55 | Tour | button | Done | screen |  |
| 55 | Tour | button | Next | screen |  |

## Units

`web/src/Units.tsx`, 8 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 25 | attention heads Each head looks for one kind of link between words, for example  | button | Head | screen |  |
| 40 | Channels | button | Channel | screen |  |
| 42 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | button | Strongest first | screen |  |
| 42 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | button | By number | screen |  |
| 45 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | text | Channel number to find | screen |  |
| 45 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | button | Find channel | screen |  |
| 47 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | slider | Share of the channels to cut, in percent | screen |  |
| 49 | channels A channel is the closest thing a model has to a neuron. The feed-forwar | button | Plan this cut for the whole model | screen |  |

## Versions

`web/src/Versions.tsx`, 12 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 18 | Rename | text | Name | fills in | sent with `PUT models/{model}/notes` |
| 19 | Rename | text | Note | fills in | sent with `PUT models/{model}/notes` |
| 20 | Rename | button | Cancel | screen |  |
| 20 | Rename | button | Save the name | acts | `PUT models/{model}/notes` |
| 33 | Versions | button | Work on this | screen |  |
| 36 | Versions | button | See its layers / See what changed | moves: visualize |  |
| 36 | Versions | button | Ask it something | moves: go |  |
| 36 | Versions | button | Rename | screen |  |
| 36 | Versions | button | All details | screen |  |
| 38 | Versions | button | Ask the model with it | moves: go |  |
| 38 | Versions | button | Build it into the model | moves: openPipeline |  |
| 41 | Model versions | button | Add one | moves: go |  |

## Visualizer

`web/src/Visualizer.tsx`, 34 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 167 | The layers and what is known about them | button | (named by the data) | screen |  |
| 168 | The layers and what is known about them | button | Model details | screen |  |
| 169 | The layers and what is known about them | button | Undo (Ctrl+Z) | screen |  |
| 169 | The layers and what is known about them | button | Redo (Ctrl+Y) | screen |  |
| 169 | The layers and what is known about them | button | Back to the original | screen |  |
| 170 | The layers and what is known about them | button | (named by the data: purpose[v][0]) | screen |  |
| 171 | The layers and what is known about them | button | Compare this model with the one it was made from, layer by layer | screen |  |
| 172 | The layers and what is known about them | button | Saved plans | screen |  |
| 172 | The layers and what is known about them | text | Name for this plan | fills in | sent with `POST experiments/{key}/configs` |
| 172 | The layers and what is known about them | button | Save | acts | `GET experiments/{key}/configs`<br>`POST experiments/{key}/configs` |
| 172 | The layers and what is known about them | button | (named by the data) | screen |  |
| 173 | The layers and what is known about them | button | Moved or added layers can be tried after the model is built / Ask the original and this design the same questi | moves: go |  |
| 174 | The layers and what is known about them | button | Model tree | screen |  |
| 174 | The layers and what is known about them | button | Details and changes | screen |  |
| 178 | Colour by: | button | Measure the layers | screen |  |
| 179 | Colour by: | button | Follow a question | screen |  |
| 183 | Add a layer | choice | Take layers from | screen |  |
| 184 | Add a layer | button | Drag layer … onto the drawing | screen |  |
| 193 | Keyboard and mouse | button | Fewer in a row | screen |  |
| 193 | Keyboard and mouse | button | More in a row | screen |  |
| 194 | Keyboard and mouse | button | All layers | screen |  |
| 194 | Keyboard and mouse | button | Layer before | screen |  |
| 194 | Keyboard and mouse | button | Next layer | screen |  |
| 196 | Keyboard and mouse | button | Remove | screen |  |
| 196 | Keyboard and mouse | button | The layer stays in the file and is skipped | screen |  |
| 196 | Keyboard and mouse | button | Attention | screen |  |
| 196 | Keyboard and mouse | button | Feed-forward | screen |  |
| 197 | Keyboard and mouse | button | Bring back | screen |  |
| 198 | Keyboard and mouse | button | Move earlier | screen |  |
| 198 | Keyboard and mouse | button | Move later | screen |  |
| 198 | Keyboard and mouse | button | Use twice (Ctrl+D) | screen |  |
| 199 | Keyboard and mouse | button | Look inside | screen |  |
| 199 | Keyboard and mouse | button | Clear the selection | screen (by hand) |  |
| 201 | Keyboard and mouse | tab | changed | screen |  |

## Wizard

`web/src/Wizard.tsx`, 26 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 18 | Kind | button | needs code / by training | screen |  |
| 27 | Something else Write down what is missing from the list. It stays on this experi | tick box | … is sorted out | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 28 | Something else Write down what is missing from the list. It stays on this experi | button | Remove … | screen |  |
| 29 | Something else Write down what is missing from the list. It stays on this experi | text | Another model / Another capability / Another optimization / Another data | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 29 | Something else Write down what is missing from the list. It stays on this experi | text | Note | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 29 | Something else Write down what is missing from the list. It stays on this experi | button | Add | screen |  |
| 66 | is created | button | Open the experiment | reads | `GET experiments`<br>`GET experiments/{key}`<br>`GET models` |
| 69 | New experiment | button | (named by the data: name) | screen |  |
| 71 | New experiment | text | Experiment name | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 72 | New experiment | long text | Description | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 73 | New experiment | button | (named by the data) | screen |  |
| 74 | New experiment | long text | Question | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 75 | New experiment | long text | Expectation | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 77 | New experiment | button | ……… / Not on this computer. Load it later under Models. | screen |  |
| 79 | New experiment | button | Browse every known method | screen |  |
| 84 | New experiment | button | (named by the data) | screen |  |
| 86 | New experiment | button | Drop what you have, or choose files Single files or a zip. After the experiment is created | screen |  |
| 87 | New experiment | file | Choose files | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 88 | New experiment | button | Leave out … | screen |  |
| 90 | What your choices need | button | One of a few words / JSON fields / When | screen |  |
| 91 | What your choices need | long text | Instructions | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 92 | What your choices need | text | Target | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 93 | What your choices need | switch | (named by the data) | fills in | sent with `POST experiments`<br>`POST experiments/{key}/uploads` |
| 97 | What your choices need | button | Back | screen |  |
| 97 | What your choices need | button | Create now / Create experiment | acts | `GET experiments`<br>`GET experiments/{key}`<br>`GET models`<br>`POST experiments`<br>`POST experiments/{key}/uploads` |
| 97 | What your choices need | button | Next | screen |  |

## cards

`web/src/cards.tsx`, 5 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 34 | What happened when it was tried | link | Source | screen |  |
| 34 | What happened when it was tried | button | From a test in this lab | moves: go |  |
| 41 | Editor | long text | Card | fills in | sent with `POST library/cards` |
| 41 | Editor | button | Cancel | screen |  |
| 41 | Editor | button | Check and save | acts | `GET library`<br>`GET library/inbox`<br>`POST library/cards` |

## parts

`web/src/parts.tsx`, 5 controls

| Line | Section | Kind | What it says | Does | Address |
|---|---|---|---|---|---|
| 18 | Tip | button | The i button beside a heading or a field: opens its explanation | screen (by hand) |  |
| 64 | This page could not be shown | button | Try again | screen (by hand) |  |
| 72 | Open an experiment first | button | No question written yet | moves: load |  |
| 73 | Open an experiment first | button | New experiment | moves: create |  |
| 74 | Open an experiment first | button | How this lab works | moves: openHelp |  |

