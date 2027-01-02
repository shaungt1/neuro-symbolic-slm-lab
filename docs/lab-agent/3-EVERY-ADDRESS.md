<!-- Written by make-map.cjs from the source. Do not edit it here. -->

# Every address, and what the agent may do with it

The lab answers **204 addresses**, and two live connections (`/api/ws` for answers that are being written, `/api/events` for news). This list is read from the running code. The level is a decision, and stands in [levels.json](levels.json).

| Level | How many | What it means |
|---|---|---|
| **look** | 104 | Reads or works something out. Nothing is saved. Runs without asking. |
| **change** | 43 | Writes into the open experiment or the library. Asks first, unless the person allowed changes for this chat. |
| **remove** | 14 | Takes something away. Always asks, one thing at a time. |
| **start** | 6 | Starts work that uses the graphics card, the disk or much time. Always asks, and shows what it will use. |
| **send** | 9 | Sends something out of this computer, or can cost money. Always asks, and says what goes where. |
| **code** | 3 | Writes or runs a program. Always asks, and shows the whole program. |
| **owner** | 25 | Only the person does this, on the page. The agent has no tool for it. It can only show where the button is. |

One live connection has a level too: `/api/ws` is **start**, because it loads a model and lets it answer.

## What is missing here

- **92 of 204 addresses have no explanation.** An agent chooses an action by its description, so for these it would have to guess. They are marked "no" below.
- **6 addresses take a form that is not described**, so a wrong field is not refused before it is used: `PATCH experiments/{key}/files/{rid}`<br>`PUT experiments/{key}/scripts/{name}`<br>`POST experiments/{key}/scripts/{name}/run`<br>`POST experiments/{key}/reseal`<br>`POST experiments/{key}/stages/{ident}/tried`<br>`PATCH experiments/{key}/stages/{ident}/tried/{attempt}`
- **8 addresses are used by no screen.** They work, and only a program or an agent reaches them: `POST experiments/{key}/reseal`<br>`POST experiments/{key}/designs/{ident}/share`<br>`DELETE shared/{ident}`<br>`GET shared`<br>`PATCH experiments/{key}/notes/{ident}`<br>`GET pool`<br>`POST grade`<br>`GET devices`
- Some fields inside an allowed address are still only for the person: `PATCH experiments/{key}`: local_only; `POST experiments`: local_only, unless it is switched on; `POST experiments/from`: local_only, unless it is switched on; `PATCH experiments/{key}/files/{rid}`: reviewed_by; `POST experiments/{key}/uploads/{token}`: vouched: the name of the person who vouches for the answers; `POST jobs`: a run on a rented computer.

## Experiments: data, graphs, scripts, stages, notes

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET kinds` | `experiments_kinds` | Everything the forms are built from. | look | yes | App, Files |
| `GET experiments` | `experiments_listing` | Every experiment in this lab | look | yes | App, Files, Import, Wizard |
| `POST experiments` | `experiments_create` | Make an experiment | change | yes | Files, Wizard |
| `GET experiments/{key}` | `experiments_view` | One experiment, and everything its page shows | look | yes | App, Bulk, CapabilityForm, Experiments, Files, Import, Library, LibraryUse, Pipelines, Stages, Wizard |
| `PATCH experiments/{key}` | `experiments_change` | Change what an experiment is | change | yes | Capabilities, Details, Experiments, Models, Scorecard, Services |
| `POST experiments/{key}/capabilities` | `experiments_add_capability` | Add one with default settings, or copy one | change | yes | CapabilityForm |
| `GET shapes` | `experiments_shapes` | Read what a design is made of | look | yes | Designer |
| `POST experiments/{key}/designs` | `experiments_start_design` | Start a design | change | yes | CapabilityForm, Explain, Methods |
| `PATCH experiments/{key}/designs/{ident}` | `experiments_change_design` | Change a design | change | yes | Designer |
| `DELETE experiments/{key}/designs/{ident}` | `experiments_drop_design` | Remove a design | remove | yes | Capabilities |
| `POST experiments/{key}/designs/{ident}/starter` | `experiments_write_starter` | Write the program to fill in | code | yes | Capabilities |
| `POST experiments/{key}/uploads` | `experiments_upload` | The raw bytes of one file or zip. It waits for review and joins nothing yet. | change | yes | Files, Wizard |
| `GET uploads/{token}/{file}` | `experiments_check_again` | **not said** | look | **no** | Files, PipelineSetup |
| `POST experiments/{key}/uploads/{token}` | `experiments_add_files` | **not said** | change | **no** | CapabilityForm, Control, Files |
| `POST experiments/{key}/files` | `experiments_write_file` | **not said** | change | **no** | ChatTools, DataEdit, Files, TestCompare |
| `PATCH experiments/{key}/files/{rid}` | `experiments_change_file` | **not said** | change | **no**, form open | DataEdit, Experiments, Files, Import |
| `DELETE experiments/{key}/files/{rid}` | `experiments_remove_file` | **not said** | remove | **no** | Files |
| `GET experiments/{key}/files/{rid}` | `experiments_read_file` | Text comes back as data, so a stored HTML page can never run in the lab's own address. | look | yes | Chat, DataEdit, Graph, GraphEdit, Reader |
| `GET experiments/{key}/scripts` | `experiments_all_scripts` | Every script this experiment keeps, with the first sentence of what each is for. | look | yes | Scripts |
| `GET experiments/{key}/scripts/{name}` | `experiments_read_script` | **not said** | look | **no** | Scripts |
| `PUT experiments/{key}/scripts/{name}` | `experiments_write_script` | **not said** | code | **no**, form open | Scripts |
| `DELETE experiments/{key}/scripts/{name}` | `experiments_remove_script` | **not said** | remove | **no** | Scripts |
| `POST experiments/{key}/scripts/{name}/run` | `experiments_run_script` | Run one of this experiment's own scripts and say exactly what happened. | code | yes, form open | Scripts |
| `POST experiments/{key}/reseal` | `experiments_reseal_files` | Read this experiment's files again after one of its own scripts rewrote them. | change | yes, form open | no screen |
| `GET experiments/{key}/files/{rid}/raw` | `experiments_raw_file` | **not said** | look | **no** | Experiments |
| `GET experiments/{key}/files/{rid}/thumbnail` | `experiments_thumbnail` | **not said** | look | **no** | Reader |
| `POST imports/look` | `experiments_look_at_table` | **not said** | look | **no** | Import |
| `POST imports/try` | `experiments_try_recipe` | **not said** | look | **no** | Files, Import |
| `POST experiments/{key}/imports` | `experiments_bring_table` | **not said** | change | **no** | Files, Import |
| `GET experiments/{key}/quality` | `experiments_check_quality` | **not said** | look | **no** | Files |
| `GET experiments/{key}/explore` | `experiments_explore_data` | Numbers about every file: how many, how long, which answers and topics. | look | yes | Import |
| `GET experiments/{key}/lengths` | `experiments_token_lengths` | **not said** | look | **no** | Files |
| `GET experiments/{key}/files/{rid}/sheet` | `experiments_review_sheet` | **not said** | look | **no** | Files |
| `POST experiments/{key}/files/{rid}/sheet` | `experiments_return_sheet` | **not said** | change | **no** | Files |
| `POST experiments/{key}/graphs` | `experiments_build_graph` | Build a graph from two tables | change | yes | Files |
| `GET experiments/{key}/graphs/{name}` | `experiments_one_graph` | Read a graph | look | yes | Chat, Graph |
| `POST experiments/restore` | `experiments_restore` | The bytes of a zip from Export. They go to a file first, because old experiments can be large. | owner | yes | Home |
| `GET experiments/{key}/brief` | `experiments_brief` | The experiment as plain text, for a person or an agent to read | look | yes | Experiments, Tools |
| `GET experiments/{key}/report` | `experiments_report` | The write-up of this experiment, as Markdown, built only from what it holds. | look | yes | Experiments |
| `GET experiments/{key}/export` | `experiments_export` | **not said** | look | **no** | Experiments, Tools |
| `GET runs` | `experiments_chats` | Chats of one experiment, or the ones that belong to none. | look | yes | Experiments |
| `GET studies` | `experiments_studies` | **not said** | look | **no** | Panels |
| `DELETE runs/{run}` | `experiments_remove_run` | Take one chat out of the history. It moves to a trash folder. | remove | yes | Experiments |
| `GET search` | `experiments_search` | **not said** | look | **no** | Home |
| `POST experiments/{key}/designs/{ident}/share` | `experiments_share_design` | Share a design | owner | yes | no screen |
| `DELETE shared/{ident}` | `experiments_unshare_design` | Take a shared design back | owner | yes | no screen |
| `GET shared` | `experiments_shared_designs` | List the shared designs | look | yes | no screen |
| `GET experiments/{key}/stages` | `experiments_all_stages` | Every stage, with what it needs and what came of it | look | yes | ChatTools, Stages |
| `POST experiments/{key}/stages` | `experiments_add_stage` | Add a stage | change | yes | Stages |
| `PATCH experiments/{key}/stages/{ident}` | `experiments_change_stage` | Change one stage | change | yes | Control, Stages |
| `DELETE experiments/{key}/stages/{ident}` | `experiments_drop_stage` | Remove a stage | remove | yes | Stages |
| `POST experiments/{key}/stages/{ident}/move` | `experiments_move_stage` | Move a stage earlier or later | change | yes | Stages |
| `GET experiments/{key}/stages/{ident}/plan/{action}` | `experiments_plan_stage` | What would run, step by step, and what still stops it. Nothing is started. | look | yes | Stages |
| `POST experiments/{key}/stages/{ident}/start/{action}` | `experiments_start_stage` | Start the work of a stage | start | yes | Stages |
| `POST experiments/{key}/stages/{ident}/tried` | `experiments_add_attempt` | Write down something tried in a stage | change | yes, form open | Stages |
| `PATCH experiments/{key}/stages/{ident}/tried/{attempt}` | `experiments_change_attempt` | Change what an attempt says | change | yes, form open | Stages |
| `DELETE experiments/{key}/stages/{ident}/tried/{attempt}` | `experiments_drop_attempt` | Remove an attempt | owner | yes | Stages |
| `POST experiments/{key}/stages/{ident}/finish` | `experiments_finish_stage` | Finish a stage | owner | yes | Stages |
| `POST experiments/{key}/stages/{ident}/reopen` | `experiments_reopen_stage` | Reopen a finished stage | owner | yes | Stages |
| `GET experiments/{key}/measures` | `experiments_measures_of` | Every finished test of this experiment against every line of its scorecard, oldest first. | look | yes | Measures |
| `GET experiments/{key}/scorecard` | `experiments_scorecard_choices` | What can be measured here, and a proposal that fits the answers of this experiment. | look | yes | Scorecard |
| `GET experiments/{key}/trial/{rid}` | `experiments_try_capabilities` | See what the capabilities add to a question | look | yes | Preview |
| `GET reuse` | `experiments_can_reuse` | What can be set up again from another experiment | look | yes | Again |
| `POST experiments/from` | `experiments_start_from` | Make an experiment set up like another one | change | yes | Again |
| `POST experiments/{key}/from` | `experiments_bring_into` | Bring part of another experiment's design into this one | change | yes | Again |
| `GET experiments/{key}/notes` | `experiments_notes_of` | The running record of an experiment | look | yes | Experiments, Stages |
| `POST experiments/{key}/notes` | `experiments_write_note` | Write a note | change | yes | Experiments, Stages |
| `PATCH experiments/{key}/notes/{ident}` | `experiments_change_note` | Change one note | change | yes | no screen |
| `DELETE experiments/{key}/notes/{ident}` | `experiments_drop_note` | Remove one note | remove | yes | Experiments |
| `GET experiments/{key}/history` | `experiments_past` | **not said** | look | **no** | History |
| `GET experiments/{key}/files/{rid}/about` | `experiments_about_file` | **not said** | look | **no** | Files |

## Capabilities, the pool, drafts

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `PUT experiments/{key}/graphs` | `capabilities_save_graph` | Save a graph | change | yes | Files, Graph, GraphEdit |
| `GET framework` | `capabilities_words` | Read what can be added | look | yes | Capabilities, CapabilityForm, Explain |
| `GET framework/recommend` | `capabilities_recommend` | Find a method that could run an idea | look | yes | CapabilityForm |
| `GET experiments/{key}/cards` | `capabilities_cards` | See the state of every capability | look | yes | Capabilities |
| `POST experiments/{key}/capabilities/new` | `capabilities_add` | Add a capability | change | yes | CapabilityForm, Control |
| `PATCH experiments/{key}/capabilities/{ident}` | `capabilities_change` | Change a capability | change | yes | CapabilityForm, Control |
| `DELETE experiments/{key}/capabilities/{ident}` | `capabilities_drop` | Remove a capability | remove | yes | Capabilities |
| `PUT experiments/{key}/capabilities/{ident}/shared` | `capabilities_share` | Share a capability or take it back | owner | yes | Capabilities, StageCapabilities |
| `GET pool` | `capabilities_pooled` | List what every experiment may use | look | yes | no screen |
| `DELETE pool/{ident}` | `capabilities_unpool` | Take an entry out of the pool | owner | yes | CapabilityForm |
| `POST experiments/{key}/pool/{ident}` | `capabilities_take` | Take a capability from the pool | change | yes | CapabilityForm |
| `GET experiments/{key}/capabilities/{ident}/exam` | `capabilities_exam` | Test the checker itself | look | yes | Capabilities |
| `POST experiments/{key}/capabilities/{ident}/what-if` | `capabilities_what_if` | Ask what would change the decision | look | yes | Capabilities |
| `GET experiments/{key}/graphs/{rid}/edit` | `capabilities_open_graph` | Open a graph to change it | look | yes | Graph, GraphEdit |
| `GET experiments/{key}/files/{rid}/graph-map` | `capabilities_graph_map` | Propose how records become graphs | look | yes | GraphEdit |
| `POST experiments/{key}/graphs/generate` | `capabilities_generate` | Make a graph for every question | change | yes | Files, GraphEdit |
| `POST experiments/{key}/draft` | `capabilities_draft` | Ask the assistant for a draft | send | yes | CapabilityForm, DataEdit, GraphEdit |

## Models, layers, folders, Hugging Face

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET models` | `models_models` | **not said** | look | **no** | App, Files, Import, Visualizer, Wizard |
| `GET models/{model}/card` | `models_card` | **not said** | look | **no** | Details |
| `GET models/{model}/parts` | `models_parts` | **not said** | look | **no** | Details |
| `GET formats` | `models_every_format` | Every format, what is possible on this computer, and what is known about this kind of model. | look | yes | Formats |
| `GET models/{model}/experts` | `models_use_of_experts` | How often each expert was chosen at the last measurement. | look | yes | Insight |
| `GET models/{model}/checks` | `models_checks` | What was measured after compressing. `report` is the same as text. | look | yes | Formats |
| `PUT models/{model}/checks/{row}` | `models_look` | **not said** | owner | **no** | Formats |
| `POST models/{model}/checks/ask` | `models_ask_about_checks` | **not said** | send | **no** | Formats |
| `GET models/{model}/layers` | `models_model_layers` | **not said** | look | **no** | Details, Models, Visualizer |
| `GET models/{model}/layers/{index}` | `models_layer_numbers` | Facts about the numbers inside one layer. Reads that layer from disk. | look | yes | Visualizer |
| `GET models/{model}/layers/{index}/units` | `models_layer_units` | The channels and heads inside one layer, and how strong each one is. | look | yes | Nodes, Visualizer |
| `GET models/{model}/cut` | `models_cut_preview` | What pruning this share of the channels would remove. Nothing is made. | look | yes | Services |
| `GET models/{model}/difference` | `models_difference` | This model beside the one it was made from, layer by layer. Reads file headers only. | look | yes | Changes |
| `GET models/{model}/difference/{index}` | `models_layer_difference` | How far the numbers of one layer moved. A page asks for one layer after another. | look | yes | Changes |
| `POST models/{model}/design` | `models_design` | What a changed model would be like. Nothing is made and nothing is loaded. | look | yes | Panels, Visualizer |
| `GET models/{model}/donors` | `models_layer_donors` | Models whose layers fit into this one, and that this experiment may use. | look | yes | Visualizer |
| `GET models/{model}/scans` | `models_layer_scans` | The newest measurement of every part of this model. | look | yes | Panels, Visualizer |
| `GET models/{model}/optimizations` | `models_model_optimizations` | **not said** | look | **no** | Control, Details, PipelineSetup, Pipelines |
| `GET models/{model}/documents` | `models_model_documents` | Documents that any experiment says are about this model. | look | yes | Files |
| `PUT models/{model}/notes` | `models_save_notes` | **not said** | change | **no** | Models, Versions |
| `GET folders` | `models_model_folders` | Where models are read from, on every drive. | look | yes | Folders |
| `POST folders` | `models_add_folder` | **not said** | owner | **no** | Folders |
| `DELETE folders` | `models_forget_folder` | Stop looking there. Nothing on the drive is touched. | owner | yes | Folders |
| `PUT folders/downloads` | `models_download_folder` | **not said** | owner | **no** | Folders |
| `GET folders/browse` | `models_browse` | **not said** | owner | **no** | Folders |
| `GET viewer` | `models_viewer_files` | **not said** | look | **no** | Models |
| `POST viewer` | `models_open_viewer` | **not said** | start | **no** | Models |
| `GET hub/search` | `models_hub_search` | **not said** | send | **no** | Models |
| `GET hub/details` | `models_hub_details` | **not said** | send | **no** | Models |

## Pipelines, jobs, tests, marking

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET pipelines` | `work_catalog` | **not said** | look | **no** | App, Files |
| `GET jobs` | `work_listing` | **not said** | look | **no** | Cloud, Files, Folders, Formats, Models, PipelineSetup, PipelineWork, Pipelines, Scoring, Services, TestDetail, TestResults, TestSetup, TestWork, Tests |
| `POST jobs` | `work_start` | Queue one or many. All are checked before the first one is queued. | start | yes | Cloud, Control, Files, Folders, Formats, Models, PipelineSetup, Pipelines, Scoring, Services, TestCompare, TestSetup |
| `POST jobs/check` | `work_check` | What would run, without running it. | look | yes | PipelineWork, Services, TestWork, Tests |
| `POST pipelines/review` | `work_review_pipeline` | What this would do, and whether it fits, before it is started. Nothing runs. | look | yes | Control, PipelineSetup, Pipelines |
| `GET pipelines/manual` | `work_pipeline_manual` | **not said** | look | **no** | manual |
| `GET jobs/{job}/log` | `work_log` | **not said** | look | **no** | PipelineWork, TestWork, Tests |
| `GET jobs/{job}/curve` | `work_curve` | **not said** | look | **no** | Insight |
| `POST jobs/{job}/again` | `work_again` | Start a job that did not finish once more. | start | yes | PipelineWork, TestWork, Tests |
| `DELETE jobs/{job}` | `work_stop` | **not said** | remove | **no** | PipelineWork, TestWork, Tests |
| `GET experiments/{key}/configs` | `work_configs` | **not said** | look | **no** | PipelineSetup, Visualizer |
| `POST experiments/{key}/configs` | `work_save_config` | **not said** | change | **no** | PipelineSetup, Visualizer |
| `DELETE experiments/{key}/configs/{pipeline}/{name}` | `work_drop_config` | **not said** | remove | **no** | PipelineSetup |
| `GET tests` | `work_tests` | **not said** | look | **no** | Details, Files, PipelineWork, Scoring, TestDetail, TestResults, TestSetup, TestWork, Tests, Versions |
| `GET tests/manual` | `work_tests_manual` | What a test is and how to read it. The same text as docs/guides/TESTS.md. | look | yes | testing |
| `POST tests/review` | `work_review_tests` | Whether these tests can start, how sure their score will be, and how long they take. Nothing runs. | look | yes | Files, Scoring, TestCompare, TestSetup |
| `GET experiments/{key}/questions/{rid}` | `work_questions` | The first questions of a set. Those of a final test stay closed. | look | yes | Files, TestSetup |
| `GET tests/compare` | `work_compare` | **not said** | look | **no** | TestCompare |
| `GET tests/verdict` | `work_verdict` | Did it work? The second test against the first, with the targets of a library card. | look | yes | Scoring |
| `POST tests/verdict` | `work_record` | Write the verdict on the library card. | change | yes | Scoring |
| `GET tests/export` | `work_export_tests` | Every test with every measure, one row each. | look | yes | TestResults |
| `GET tests/{run}/export` | `work_export_answers` | Every answer of one test, one row each. | look | yes | TestDetail |
| `GET tests/{run}` | `work_detail` | **not said** | look | **no** | Scoring, TestCompare, TestDetail, TestResults, TestSetup |
| `PUT tests/{run}/name` | `work_name_test` | **not said** | change | **no** | TestResults |
| `POST tests/{run}/again` | `work_test_again` | The same test once more, with the same settings. | start | yes | Scoring, TestCompare, TestDetail, TestResults, TestSetup |
| `GET tests/{run}/measures` | `work_all_measures` | Every measure of the library this test can give, in the order of the library. | look | yes | Scoring |
| `GET tests/{run}/judge/{rubric}` | `work_judge` | **not said** | look | **no** | Scoring |
| `POST tests/{run}/judge/{rubric}` | `work_judge_step` | The connected assistant marks the next few answers. | send | yes | Scoring |
| `GET tests/{run}/judge/{rubric}/sheet` | `work_judge_sheet` | **not said** | look | **no** | Scoring |
| `POST tests/{run}/judge/{rubric}/marks` | `work_judge_marks` | Marks that another AI or an agent gave. | owner | yes | Scoring |
| `GET experiments/{key}/answers/{rid}` | `work_questions_for_elsewhere` | **not said** | look | **no** | Scoring |
| `POST experiments/{key}/answers/{rid}` | `work_bring` | Answers of a model the lab cannot run, marked like any other test. | change | yes | Scoring |
| `POST grade` | `work_mark` | Mark one answer without an experiment. Nothing is saved. | look | yes | no screen |
| `PUT tests/{run}/grade` | `work_grade` | **not said** | owner | **no** | Scoring, TestCompare, TestDetail, TestSetup |

## Question lists

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET bulk` | `bulk_listing` | **not said** | look | **no** | Bulk |
| `POST bulk` | `bulk_upload` | A table as CSV, TSV, XLSX, JSON, JSONL or YAML. | change | yes | Bulk, ChatTools |
| `POST bulk/set` | `bulk_from_set` | **not said** | change | **no** | Bulk |
| `GET bulk/{ident}` | `bulk_view` | **not said** | look | **no** | Bulk |
| `PUT bulk/{ident}` | `bulk_setup` | **not said** | change | **no** | Bulk |
| `DELETE bulk/{ident}` | `bulk_drop` | **not said** | remove | **no** | Bulk |
| `POST bulk/{ident}/keep` | `bulk_keep` | Make the list a question set of an experiment. | change | yes | Bulk |
| `PUT bulk/{ident}/mark` | `bulk_decide` | **not said** | owner | **no** | Bulk |
| `POST bulk/{ident}/run` | `bulk_run` | **not said** | start | **no** | Bulk |
| `DELETE bulk/{ident}/run` | `bulk_halt` | **not said** | remove | **no** | Bulk |
| `GET bulk/{ident}/export` | `bulk_export` | **not said** | look | **no** | Bulk |

## The library

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET library` | `library_listing` | **not said** | look | **no** | Import, Library, LibraryUse, Scoring, cards |
| `GET library/audit` | `library_audit` | **not said** | look | **no** | Library |
| `GET library/cards/{kind}/{ident}` | `library_source` | **not said** | look | **no** | Library, LibraryUse |
| `DELETE library/cards/{kind}/{ident}` | `library_remove` | **not said** | remove | **no** | Library, LibraryUse |
| `GET library/templates/{kind}` | `library_template` | **not said** | look | **no** | Library |
| `POST library/check` | `library_check` | What a pasted card or answer holds, and what is wrong with it. Nothing is saved. | look | yes | Library |
| `POST library/cards` | `library_save` | **not said** | change | **no** | Library, cards |
| `POST library/use` | `library_use` | **not said** | change | **no** | Library, LibraryUse |
| `GET library/plan` | `library_plan` | **not said** | look | **no** | Library, LibraryUse |
| `GET library/inbox` | `library_inbox` | **not said** | look | **no** | Library, LibraryUse, cards |
| `POST library/inbox` | `library_receive` | **not said** | change | **no** | Library |
| `POST library/inbox/file` | `library_receive_file` | **not said** | change | **no** | Library |
| `GET library/brief` | `library_brief` | **not said** | look | **no** | Library |
| `POST library/inbox/{item}/draft` | `library_draft` | Let the connected assistant write the cards. | send | yes | Library |
| `POST library/inbox/{item}/answer` | `library_answer` | **not said** | change | **no** | Library |
| `PATCH library/inbox/{item}` | `library_change` | **not said** | change | **no** | Library |
| `POST library/import` | `library_bring` | **not said** | send | **no** | Library |

## The catalogue of described methods

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET catalogue` | `catalogue_listing` | Short rows for a list or a picker. The full text of one entry comes from /api/catalogue/{ident}. | look | yes | Explain, Library, Methods |
| `GET catalogue/{ident}` | `catalogue_entry` | Everything an information dialog shows for one method. | look | yes | Explain, Library |

## This computer, keys, the assistant, the cloud

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET devices` | `settings_device_report` | **not said** | look | **no** | no screen |
| `GET machine` | `settings_profile` | **not said** | look | **no** | Settings |
| `GET build` | `settings_build` | Which copy of the lab's own code this server is running. | look | yes | App, Files |
| `POST refresh` | `settings_refresh` | Read every experiment, saved file and model folder again. | change | yes | Folders, Settings |
| `POST reset` | `settings_reset` | Unload every model. Nothing saved is touched. | remove | yes | Settings |
| `GET assistant` | `settings_status` | **not said** | look | **no** | App, Files, Settings |
| `POST assistant` | `settings_connect` | **not said** | owner | **no** | Settings |
| `DELETE assistant` | `settings_disconnect` | **not said** | owner | **no** | Settings |
| `POST assistant/models` | `settings_offered` | What this service offers, to choose from. | owner | yes | Settings |
| `GET keys` | `settings_saved_keys` | **not said** | owner | **no** | Settings |
| `POST keys` | `settings_add_key` | **not said** | owner | **no** | Settings |
| `PATCH keys/{ident}` | `settings_change_key` | **not said** | owner | **no** | Settings |
| `DELETE keys/{ident}` | `settings_remove_key` | **not said** | owner | **no** | Settings |
| `POST assistant/ask` | `settings_ask` | **not said** | send | **no** | Experiments, Files |
| `GET cloud` | `settings_cloud_settings` | **not said** | owner | **no** | Cloud |
| `PUT cloud` | `settings_change_cloud` | **not said** | owner | **no** | Cloud |
| `POST cloud/check` | `settings_check_cloud` | Asks AWS whether a run could start. Changes nothing. | send | yes | Cloud |
| `POST cloud/plan` | `settings_plan_cloud` | What a run would send and cost at most. Starts nothing. | look | yes | Cloud, PipelineSetup |

## Guides

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET guides` | `guides_every_guide` | **not said** | look | **no** | guides |

## Saved chats

| Address | Name for the agent | What it does | Level | Explained | Used on |
|---|---|---|---|---|---|
| `GET chats` | `chats_listing` | Every conversation of one experiment, or the ones that belong to none. | look | yes | ChatTools |
| `GET chats/writing` | `chats_writing` | The answer that is being written now. A page that was refreshed uses this to find it again. | look | yes | Chat |
| `GET chats/{ident}` | `chats_read` | **not said** | look | **no** | Chat, ChatTools |
| `DELETE chats/{ident}` | `chats_remove` | Take a whole conversation out of the history. Its files move to a trash folder. | remove | yes | ChatTools |

