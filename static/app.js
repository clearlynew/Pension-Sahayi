/* Pension Sahayi front end. The server owns the dialogue; this file renders each `view`,
 * handles the microphone (Wispr Flow, with Web Speech / typing fallbacks) and plays Malayalam speech. */
const I = {
  title: ["പെൻഷൻ സഹായി", "Pension Sahayi"], tab_talk: ["സംസാരിക്കാം", "Talk"], tab_cases: ["എന്റെ ആവശ്യങ്ങൾ", "Cases"],
  tab_family: ["കുടുംബം", "Family"], tab_portal: ["പോർട്ടൽ", "Portal"],
  portal_h: ["പരിശീലന പെൻഷൻ പോർട്ടൽ", "Practice pension portal"], pg_read: ["ഈ പേജ് വായിച്ചു തരൂ", "Read this page to me"],
  pg_fill: ["എന്റെ വിവരങ്ങൾ ചേർക്കൂ", "Fill in my details"], pg_start: ["ഇതിന് കത്ത് തയ്യാറാക്കാം", "Get the letter for this"],
  pg_rule: ["ഇതൊരു സാങ്കൽപ്പിക പരിശീലന സൈറ്റാണ്. ഞാൻ ഒന്നും സമർപ്പിക്കില്ല; 'സമർപ്പിക്കൂ' നിങ്ങൾ തന്നെ അമർത്തണം.",
            "This is a made-up practice site. I never submit anything; you press Submit yourself."],
  pg_status: ["ഇത് പെൻഷൻ നില നോക്കുന്ന പേജ്. അടയാളപ്പെടുത്തിയ ബോക്സിൽ പെൻഷൻ ഐഡി ടൈപ്പ് ചെയ്ത് 'Show status' അമർത്തൂ. ഉദാഹരണം: MOCK-0451.",
              "This page checks the pension status. Type the pension ID in the marked box and tap 'Show status'. For example MOCK-0451."],
  pg_form: ["ഇത് പേര് തിരുത്താനുള്ള ഫോം. 'എന്റെ വിവരങ്ങൾ ചേർക്കൂ' എന്ന് പറയൂ; ഓരോ ബോക്സും നിങ്ങൾ സമ്മതിച്ചാൽ മാത്രം ഞാൻ പൂരിപ്പിക്കും.",
            "This is the name correction form. Say 'fill in my details' and I will fill each box, but only after you say yes."],
  pg_reading: ["പേജ് വായിക്കുന്നു…", "Reading the page…"], pg_failed: ["പേജ് വായിക്കാൻ പറ്റിയില്ല.", "I could not read the page."],
  pg_no: ["ഞാൻ പറയാം", "I'll say it"], pg_right: ["ശരിയാണ്", "That's right"], pg_wrong: ["അല്ല, വീണ്ടും", "No, again"],
  pg_didit: ["ചെയ്തു, അടുത്തത്", "Done, next"], pg_open: ["ശരി, തുറക്കൂ", "Yes, open it"], pg_notnow: ["ഇപ്പോൾ വേണ്ട", "Not now"],
  pg_filled: ["ചേർത്തു.", "Filled."], pg_skipped: ["ഒഴിവാക്കി.", "Skipped."],
  pg_again: ["മനസ്സിലായില്ല. ഒന്നുകൂടി പറയൂ, അല്ലെങ്കിൽ ബട്ടൺ തൊടൂ.", "I did not catch that. Say it again, or tap a button."],
  pg_nosecret: ["കോഡോ പാസ്‌വേഡോ എന്നോട് പറയരുത്. അത് നിങ്ങൾ തന്നെ ടൈപ്പ് ചെയ്യൂ.", "Please don't tell me a code or password. Type it yourself."],
  pg_pagedone: ["ഈ പേജിൽ ഞാൻ ചെയ്യേണ്ടത് കഴിഞ്ഞു. ബട്ടൺ അമർത്തിയാൽ അടുത്ത പേജിലും ഞാൻ സഹായിക്കാം.", "That is all on this page. Press the button, and I will guide you on the next page too."],
  pg_q: ["ഇത് ചേർക്കട്ടെ?", "Shall I fill this in?"], pg_yes: ["ചേർക്കൂ", "Fill it"], pg_skip: ["വേണ്ട", "Skip"],
  pg_none: ["ഈ പേജിൽ എനിക്ക് പൂരിപ്പിക്കാവുന്ന ബോക്സുകളില്ല.", "There is nothing on this page I can fill from your details."],
  pg_done: ["കഴിഞ്ഞു. പെൻഷൻ ഐഡിയും മൊബൈൽ നമ്പറും നിങ്ങൾ തന്നെ ടൈപ്പ് ചെയ്യൂ. ഫോം ഒന്നുകൂടി നോക്കി, ശരിയാണെങ്കിൽ 'Submit' നിങ്ങൾ അമർത്തൂ.",
            "Done. Type the pension ID and mobile number yourself. Check the form once more, and if it is right, press Submit yourself."],
  pg_say: ["പറയാം: 'ഈ പേജ് വായിച്ചു തരൂ', 'എന്റെ വിവരങ്ങൾ ചേർക്കൂ', 'കത്ത് തയ്യാറാക്കൂ'.", "You can say: 'read this page', 'fill in my details', 'get the letter'."], replay: ["വീണ്ടും കേൾക്കാം", "Replay"], type: ["ടൈപ്പ് ചെയ്യാം", "Type instead"],
  send: ["അയയ്ക്കൂ", "Send"], placeholder: ["ഇവിടെ എഴുതാം...", "Type a message..."], yes: ["ശരി", "Yes"], no: ["അല്ല", "No"], send_yes: ["ശരി, അയയ്ക്കൂ", "Yes, send it"],
  change: ["മാറ്റണം", "Change it"], cancel: ["വേണ്ട", "No, don't send"], start: ["തുടങ്ങാം", "Start"],
  splash: ["പെൻഷൻ പ്രശ്നങ്ങളിൽ ഞാൻ സഹായിക്കും. മലയാളത്തിൽ സംസാരിച്ചാൽ മതി.", "I help with pension problems. Just speak in Malayalam or English."],
  display: ["അക്ഷര വലുപ്പം", "Text size"], privacy_link: ["സ്വകാര്യതാ അറിയിപ്പ്", "Privacy notice"],
  consent_more: ["നിങ്ങളുടെ വിവരങ്ങൾ എങ്ങനെ ഉപയോഗിക്കുന്നു എന്ന് വായിക്കൂ", "Read how your details are used"],
  demo_bar: ["ഡെമോ · സാങ്കൽപ്പിക ആളുകൾ", "Demo · made-up people"], dm_size: ["അക്ഷര വലുപ്പം", "Text size"], dm_theme: ["വെളിച്ചം / ഇരുട്ട്", "Light / dark"], dm_motion: ["ചലിക്കുന്ന ചിത്രങ്ങൾ", "Moving pictures"],
  resume_splash: ["നമുക്ക് നിർത്തിയിടത്തുനിന്ന് തുടരാം.", "Let us continue where we stopped."],
  tap_to_speak: ["സംസാരിക്കാൻ തൊടൂ", "Tap to speak"], listening: ["കേൾക്കുന്നു… (നിർത്താൻ തൊടൂ)", "Listening… (tap to stop)"],
  speaking: ["പറയുന്നു… (നിർത്താൻ തൊടൂ)", "Speaking… (tap to stop)"], thinking: ["ആലോചിക്കുന്നു…", "Thinking…"],
  still: ["ഇപ്പോഴും സംസാരിക്കുന്നുണ്ടോ?", "Still speaking?"], heard: ["കേട്ടത്", "Heard"],
  cases_h: ["എന്റെ ആവശ്യങ്ങൾ", "My cases"], rem_h: ["ഓർമ്മപ്പെടുത്തലുകൾ", "Reminders"],
  time_note: ["ഇത് ഒരു പരീക്ഷണ സൗകര്യം മാത്രമാണ്. സമയം കടന്നുപോയതായി ആപ്പ് ഭാവിക്കുന്നു; അതിനാൽ 15, 30 ദിവസത്തിനു ശേഷം എന്ത് സംഭവിക്കും എന്ന് കാത്തിരിക്കാതെ കാണാം. ഒന്നും ശരിക്കും അയയ്ക്കില്ല.",
              "A testing aid only. It pretends time has passed, so you can see what happens after 15 and 30 days without waiting. Nothing real is sent."],
  ff1: ["1 ദിവസം കഴിഞ്ഞു", "1 day later"], ff7: ["1 ആഴ്ച കഴിഞ്ഞു", "1 week later"], ff15: ["15 ദിവസം കഴിഞ്ഞു", "15 days later"],
  ff30: ["30 ദിവസം കഴിഞ്ഞു", "30 days later"],
  back: ["↩ പിന്നോട്ട്", "↩ Back"], sure: ["ഉറപ്പാണോ?", "Are you sure?"],
  priv_h: ["സ്വകാര്യത", "Privacy"], priv_note: ["നിങ്ങളുടെ എല്ലാ വിവരങ്ങളും കത്തുകളും ഇവിടെ നിന്ന് എന്നെന്നേക്കുമായി മായ്ക്കാം.", "Erase all your details, letters and reminders for good."],
  today: ["ഇന്നത്തെ തീയതി (സിമുലേറ്റഡ്)", "Today (simulated)"], ff: ["ദിവസങ്ങൾ മുന്നോട്ട്", "Fast-forward days"], go: ["പോകൂ", "Go"],
  mode_h: ["കത്ത് അയയ്ക്കുന്ന രീതി (സിമുലേറ്റഡ്)", "How a letter is sent (simulated)"],
  mode_direct: ["നേരിട്ട്: ആപ്പ് കത്ത് 'അയച്ച്' ഒരു സാങ്കൽപ്പിക റഫറൻസ് നമ്പർ തരും", "Direct: the app pretends to send it and gives a made-up reference number"],
  mode_guided: ["ഗൈഡഡ്: നിങ്ങൾ തന്നെ അയച്ച് കിട്ടിയ റഫറൻസ് നമ്പർ ആപ്പിനോട് പറയും", "Guided: you send it yourself and tell the app the reference number you got"],
  delete: ["എന്റെ വിവരങ്ങൾ മായ്ക്കൂ", "Delete my data"], wa_sub: ["സിമുലേറ്റഡ് വാട്സ്ആപ്പ്", "Simulated WhatsApp"],
  wa_foot: ["കുടുംബത്തിന്റെ 👍 അനുമതിയല്ല. പെൻഷൻകാരന്റെ സ്വന്തം 'ശരി' മാത്രമേ കത്ത് അയയ്ക്കൂ.",
            "A family 👍 is not approval. Only the pensioner's own yes sends a letter."],
  settings_h: ["ക്രമീകരണങ്ങൾ", "Settings"], voice_h: ["ശബ്ദം", "Voice"], voice_f: ["സ്ത്രീ ശബ്ദം", "Female voice"], voice_m: ["പുരുഷ ശബ്ദം", "Male voice"],
  narr_h: ["സംസാര സഹായം", "Spoken help"], look_h: ["രൂപം", "Look"], lang_h: ["ഭാഷ", "Language"], close: ["അടയ്ക്കൂ", "Close"],
  voice_mute: ["ശബ്ദം ഓഫ് ആക്കുക", "Turn the voice off"], voice_unmute: ["ശബ്ദം ഓൺ ആക്കുക", "Turn the voice on"],
  motion_off: ["ചലനം നിർത്തുക", "Stop moving pictures"], motion_on: ["ചലനം തുടങ്ങുക", "Start moving pictures"],
  voice_name: ["ശബ്ദം (മറുപടി ഉറക്കെ വായിക്കും)", "Voice (replies read aloud)"], screen_help_name: ["സ്ക്രീൻ വിശദീകരണം", "Screen explanations"],
  improve_name: ["ആപ്പ് നന്നാക്കാൻ സഹായിക്കൂ", "Help improve the app"], ai_name: ["AI മോഡൽ (ഓഫ് ആയാൽ നിയമങ്ങൾ മാത്രം)", "AI model (off: rules only)"],
  later_lbl: ["പിന്നെ", "Later"], finish_first: ["ആദ്യം സ്ക്രീനിലെ ചോദ്യത്തിന് ഉത്തരം നൽകൂ, എന്നിട്ട് വീണ്ടും ശ്രമിക്കൂ.", "Answer the question on the screen first, then try again."],
  on_lbl: ["ഓൺ", "On"], off_lbl: ["ഓഫ്", "Off"], title_alt: ["Pension Sahayi", "പെൻഷൻ സഹായി"],
  theme_auto: ["ഓട്ടോ", "Auto"], theme_light: ["ലൈറ്റ്", "Light"], theme_dark: ["ഡാർക്ക്", "Dark"],
  attn: ["കാര്യം നിങ്ങളെ കാത്തിരിക്കുന്നു", "needs you"], see: ["കാണൂ", "See"], next_h: ["അടുത്തത്", "Next"],
  print_btn: ["അച്ചടിക്കൂ / PDF ആക്കൂ", "Print / save as PDF"], wa_btn: ["വാട്സ്ആപ്പിൽ പങ്കിടൂ", "Share on WhatsApp"],
  print_official: ["ഔദ്യോഗിക കത്ത് (മലയാളം)", "Official letter (Malayalam)"], print_meaning: ["ഇംഗ്ലീഷിൽ ഇതിന്റെ അർത്ഥം (മനസ്സിലാക്കാൻ മാത്രം, അയയ്ക്കാനുള്ളതല്ല)", "English meaning (to help you understand; not the letter to send)"],
  print_foot: ["പെൻഷൻ സഹായി ഉപയോഗിച്ച് തയ്യാറാക്കിയത്", "Drafted with Pension Sahayi"],
  read_again: ["വീണ്ടും വായിക്കൂ", "Read again"], read_slow: ["പതുക്കെ വായിക്കൂ", "Read slowly"],
  sit_h: ["അല്ലെങ്കിൽ എന്താണ് സംഭവിച്ചതെന്ന് തൊട്ട് കാണിക്കൂ:", "Or just tap what happened:"],
  appeal_hint: ["അപ്പീൽ കൂടുതൽ ശക്തമായ നടപടിയാണ്. സാധാരണ ആദ്യം ഓഫീസിനെ ഓർമ്മിപ്പിച്ച് നോക്കാം.", "An appeal is the stronger step. Usually try a reminder to the office first."],
  case_id: ["കേസ് ഐഡി (ഈ ആപ്പിൽ മാത്രം, സർക്കാർ റഫറൻസ് അല്ല)", "Case ID (this app only, not a government reference)"],
  not_connected: ["ഈ ആപ്പ് കേരള സർക്കാരിന്റെ ഒരു സംവിധാനവുമായും ബന്ധിപ്പിച്ചിട്ടില്ല.", "This app is not connected to any Kerala Government system."],
  or_demo: ["അല്ലെങ്കിൽ ഒരു ഡെമോ പരീക്ഷിക്കൂ (ലോഗിൻ വേണ്ട)", "Or try a demo (no sign-in)"], back_home: ["ആദ്യ പേജിലേക്ക്", "Home"],
  ok: ["ശരി", "OK"], cancel_btn: ["വേണ്ട", "Cancel"], sure_h: ["ഉറപ്പാണോ?", "Are you sure?"], flag_h: ["തെറ്റ് ചൂണ്ടിക്കാട്ടുക", "Flag a mistake"],
  flag_send: ["അയയ്ക്കൂ", "Send"], today_lbl: ["ഇന്ന്", "Today"],
  more_opts: ["ഇതൊന്നുമല്ല, കൂടുതൽ കാണിക്കൂ", "None of these, show more"], other_opt: ["മറ്റൊന്ന് (ഞാൻ എഴുതാം)", "Other (I will type it)"],
  pick_h: ["ഒന്ന് തൊടൂ, അല്ലെങ്കിൽ താഴെ എഴുതാം:", "Tap one, or type below:"], dont_know: ["അറിയില്ല, ജില്ല വഴി കണ്ടെത്താം", "I don't know, find it by district"],
  back_districts: ["← ജില്ലകളിലേക്ക്", "← Back to districts"], page_of: ["പേജ്", "Page"],
  st_started: ["തുടങ്ങി", "Started"], st_sent: ["അയച്ചു", "Sent"], st_wait: ["കാത്തിരിപ്പ്", "Waiting"], st_esc: ["അപ്പീൽ", "Escal\u00adated"], st_done: ["പരിഹരിച്ചു", "Resol\u00adved"],   /* soft hyphens: narrow phones break "Escal-ated", not "Escalate-d" */
  level_n: ["അപ്പീൽ തലം", "Appeal level"], letter_to: ["ലഭിക്കുന്നത്", "To"], letter_h: ["കത്ത്", "Letter"],
  wa_letter: ["കത്ത് (ഡ്രാഫ്റ്റ്)", "Letter (draft)"], wa_tap: ["കാണാൻ തൊടൂ", "Tap to view"], wa_you: ["പെൻഷൻ സഹായി", "Pension Sahayi"],
  demo_note: ["ഒരാളെ തിരഞ്ഞെടുക്കൂ. ലോഗിൻ വേണ്ട. ഓരോ തവണയും നിങ്ങൾക്ക് സ്വന്തമായ ഒരു പകർപ്പ് കിട്ടും, അതിനാൽ എന്ത് ചെയ്താലും മറ്റുള്ളവരെ ബാധിക്കില്ല. എല്ലാ ആളുകളും വിവരങ്ങളും സാങ്കൽപ്പികമാണ്.",
             "Pick a person. No sign-in needed. You get your own private copy each time, so nothing you do affects anyone else. All people and details are made up."],
  p_fresh: ["പുതുതായി തുടങ്ങാം", "Start fresh"], p_fresh_d: ["മേരിയുടെ വിവരങ്ങൾ നിറച്ചിട്ടുണ്ട്, ആവശ്യങ്ങളൊന്നുമില്ല. പ്രശ്നം പറഞ്ഞ് തുടങ്ങാം.", "Mary's details are already filled in and there are no cases yet. Tell it a problem and go from the start."],
  p_mary: ["മേരി · പെൻഷൻകാരി", "Mary · pensioner"], p_mary_d: ["ഫിഷറീസ് പെൻഷൻ മുടങ്ങി, കത്ത് അയച്ച് 19 ദിവസം. ഫോളോ-അപ്പ് കത്ത് തയ്യാർ.", "Fisheries pension stopped, letter sent 19 days ago. A follow-up is due."],
  p_rahul: ["രാഹുൽ · സഹായി", "Rahul · caregiver"], p_rahul_d: ["അമ്മ കുഞ്ഞമ്മയ്ക്ക് വേണ്ടി. മസ്റ്ററിംഗ് അപേക്ഷയും ഒരു ഡ്രാഫ്റ്റ് പരാതിയും.", "Helping his mother Kunjamma. A mustering request and a draft complaint."],
  p_lakshmi: ["ലക്ഷ്മി · പരാതി", "Lakshmi · complaint"], p_lakshmi_d: ["പരാതി അപ്പീൽ വരെ എത്തി; പഴയ ഒരു ആവശ്യം പരിഹരിച്ചു.", "A complaint taken all the way to an appeal, plus one resolved case."],
  login_accts: ["മാതൃകാ നമ്പറുകൾ: 9000000001, 9000000002, 9000000003 എന്നിവ തയ്യാറായ അക്കൗണ്ടുകൾ തുറക്കും; മറ്റേതൊരു നമ്പറും പുതിയ അക്കൗണ്ട് ആണ്.", "Prototype numbers: 9000000001, 9000000002 and 9000000003 open the ready-made accounts; any other number starts a new account."],
  listen: ["കേൾക്കൂ", "Listen"], voice_on: ["ശബ്ദം ഓൺ", "Voice on"], voice_off: ["ശബ്ദം ഓഫ്", "Voice off"], logout: ["ലോഗൗട്ട്", "Log out"],
  login_h: ["ലോഗിൻ", "Sign in"], login_next: ["അടുത്തത്", "Next"], login_send: ["ശരി, കോഡ് അയയ്ക്കൂ", "Yes, send the code"],
  inst_h: ["ഫോണിൽ ആപ്പ് ആയി വെക്കാം", "Put it on your phone's home screen"],
  inst_btn: ["ഹോം സ്ക്രീനിൽ ചേർക്കൂ", "Add to home screen"],
  inst_note: ["ഒരു ആപ്പ് പോലെ ഐക്കണിൽ തൊട്ട് തുറക്കാം. ഒന്നും ഡൗൺലോഡ് ചെയ്യേണ്ട, സ്ഥലം വേണ്ട.", "Open it from an icon, like an app. Nothing big to download."],
  inst_ios: ["iPhone-ൽ ഇങ്ങനെ ചേർക്കാം:", "On an iPhone, add it like this:"],
  ios_1: ["Safari-യുടെ താഴെ 'Share' ബട്ടൺ (മുകളിലേക്കുള്ള അമ്പ്) തൊടൂ.", "In Safari, tap the Share button (the arrow pointing up)."],
  ios_2: ["'Add to Home Screen' തൊടൂ.", "Tap 'Add to Home Screen'."],
  ios_3: ["'Add' തൊടൂ. ഇനി ഹോം സ്ക്രീനിലെ ഐക്കണിൽ നിന്ന് തുറക്കാം.", "Tap 'Add'. Now open it from the icon on your home screen."],
  inst_done: ["ചേർത്തു. ഇനി ഹോം സ്ക്രീനിലെ പെൻഷൻ സഹായി ഐക്കണിൽ തൊട്ട് തുറക്കാം.", "Added. Open Pension Sahayi from the icon on your home screen."],
  inst_how: ["ബ്രൗസറിന്റെ മെനുവിൽ (⋮) 'Add to Home screen' അല്ലെങ്കിൽ 'Install app' തൊടൂ.", "In the browser menu (⋮), tap 'Add to Home screen' or 'Install app'."],
  sv_btn: ["ശബ്ദ നിയന്ത്രണം", "Voice controls"],
  sv_listen: ["ഒരു ക്രമീകരണം പറയൂ…", "Say a setting…"],
  sv_try: ["ഉദാ: 'അക്ഷരം വലുതാക്കൂ', 'ഇരുണ്ട നിറം', 'പതുക്കെ പറയൂ', 'ശബ്ദം ഓഫ്', 'English'", "For example: 'bigger text', 'dark mode', 'speak slowly', 'voice off', 'Malayalam'"],
  sv_done: ["ചെയ്തു: ", "Done: "],
  sv_miss: ["ക്രമീകരണം മനസ്സിലായില്ല. ഉദാ: 'അക്ഷരം വലുതാക്കൂ'. ചാറ്റിലേക്ക് ഒന്നും അയച്ചില്ല.", "I didn't catch a setting. Try 'bigger text'. Nothing was sent to the chat."],
  login_note_sms: ["കോഡ് എസ്എംഎസ് ആയി വരും. ആരോടും പറയരുത്. മാതൃകാ നമ്പറുകൾക്ക് (9000000001–3) എസ്എംഎസ് വേണ്ട; ഏത് ആറ് അക്കവും മതി.",
                   "The code comes by SMS. Never tell it to anyone. The example numbers (9000000001–3) need no SMS; any six digits work."],
  slot_fix: ["തെറ്റിയ അക്കത്തിൽ തൊട്ടാൽ അവിടെ നിന്ന് വീണ്ടും നൽകാം.", "Tap a wrong digit to type again from there."],
  resend_in: ["{n} സെക്കൻഡ് കഴിഞ്ഞ് വീണ്ടും അയയ്ക്കാം", "Send again in {n} s"],
  login_change: ["നമ്പർ മാറ്റണം", "Change the number"], login_verify: ["ലോഗിൻ ചെയ്യൂ", "Sign in"], login_resend: ["കോഡ് വീണ്ടും അയയ്ക്കൂ", "Send the code again"],
  login_note: ["മാതൃകാ പതിപ്പ്: ശരിക്കുള്ള എസ്എംഎസ് പോകില്ല; ഏത് ആറ് അക്കവും സ്വീകരിക്കും.", "Prototype: no real SMS is sent; any 6 digits are accepted."],
  reset: ["↺ ഡെമോ ഡാറ്റ റീസെറ്റ് ചെയ്യൂ", "↺ Reset demo data"],
  reset_ask: ["ഈ അക്കൗണ്ടിലെ ആവശ്യങ്ങളും സംഭാഷണവും ആദ്യത്തെ അവസ്ഥയിലേക്ക് മാറ്റട്ടെ?", "Put this account's cases and chat back to how they started?"], logout_ask: ["ഈ ഉപകരണത്തിൽ നിന്ന് ലോഗൗട്ട് ചെയ്യട്ടെ?", "Log out on this device?"],
  reset_done: ["ഡെമോ ഡാറ്റ റീസെറ്റ് ചെയ്തു.", "Demo data reset."],
  tg_h: ["ടെലിഗ്രാമിൽ കുടുംബത്തിന് യഥാർത്ഥ അറിയിപ്പുകൾ", "Real updates for family on Telegram"],
  tg_t: ["ഇവിടെ കാണിക്കുന്ന ചാറ്റ് ഒരു മാതൃക മാത്രം. ഇതേ വിവരങ്ങൾ കുടുംബാംഗത്തിന് ടെലിഗ്രാമിൽ ലഭിക്കും: അവരുടെ ഫോണിൽ കോഡ് സ്കാൻ ചെയ്ത് Start അമർത്തിയാൽ മതി. അവർക്ക് തെറ്റ് ചൂണ്ടിക്കാട്ടാം; അംഗീകരിക്കാനാവില്ല.",
         "The chat shown here is a simulation. A family member can get the same updates on Telegram: they scan the code with their phone and press Start. They can flag a mistake, never approve."],
  tg_link_btn: ["കോഡ് കാണിക്കൂ", "Show the code"], tg_open: ["ടെലിഗ്രാമിൽ തുറക്കൂ", "Open in Telegram"],
  tg_once: ["ഈ കോഡ് ഒരു തവണ, 15 മിനിറ്റിനുള്ളിൽ മാത്രം പ്രവർത്തിക്കും.", "This code works once, for 15 minutes."],
  tg_stop: ["ടെലിഗ്രാം അറിയിപ്പുകൾ നിർത്തൂ", "Stop Telegram updates"], tg_none: ["ഇതുവരെ ആരെയും ബന്ധിപ്പിച്ചിട്ടില്ല.", "No one is linked yet."],
  tg_fail: ["ടെലിഗ്രാമുമായി ബന്ധപ്പെടാനായില്ല. കുറച്ച് കഴിഞ്ഞ് വീണ്ടും ശ്രമിക്കൂ.", "Could not reach Telegram. Try again in a moment."],
  tg_stop_q: ["ബന്ധിപ്പിച്ച കുടുംബാംഗത്തെ അറിയിക്കും; പിന്നെ സന്ദേശങ്ങൾ വരില്ല.", "The linked family member is told, and gets no more messages."],
  tg_linked: ["ബന്ധിപ്പിച്ചു ✔", "Linked ✔"], tg_stopped: ["ടെലിഗ്രാം അറിയിപ്പുകൾ നിർത്തി", "Telegram updates stopped"],
  seen: ["👍 കണ്ടു", "👍 Seen"], flag: ["⚠ തെറ്റ് ചൂണ്ടിക്കാട്ടുക", "⚠ Flag a mistake"], flag_ask: ["എന്താണ് തെറ്റ്?", "What is wrong?"],
  fam_off: ["കുടുംബത്തെ അറിയിക്കാൻ സമ്മതിച്ചിട്ടില്ല.", "Family updates are off."],
  tick: ["പെൻഷൻകാരൻ സമ്മതിക്കുന്നു", "The pensioner agrees"], letter_note: ["കത്ത് മലയാളത്തിലാണ്.", "The letter is in Malayalam."],
  edit: ["തിരുത്തുക", "Edit"], save: ["സേവ് ചെയ്യൂ", "Save"], skip: ["അറിയില്ല / ഒഴിവാക്കൂ", "Don't know / skip"],
  no_cases: ["ഇതുവരെ ആവശ്യങ്ങളില്ല. പ്രശ്നം പറഞ്ഞു തുടങ്ങിയാൽ ഇവിടെ കാണാം.", "No cases yet. Tell me a problem and it will show up here."], no_rem: ["ഓർമ്മപ്പെടുത്തലുകളില്ല.", "No reminders."],
  pending: ["ഒരു കാര്യം കാത്തിരിക്കുന്നു", "Something is waiting for you"], hear: ["കേൾക്കൂ", "Hear it"],
  sim: ["സിമുലേറ്റഡ്", "Simulated"], ref: ["റഫറൻസ്", "Reference"],
  mic_blocked: ["മൈക്ക് അനുവദിച്ചിട്ടില്ല. വിലാസ ബാറിലെ പൂട്ടിന്റെ ചിഹ്നത്തിൽ തൊട്ട് മൈക്രോഫോൺ 'അനുവദിക്കുക' ആക്കൂ, എന്നിട്ട് വീണ്ടും ശ്രമിക്കൂ. ഇപ്പോൾ ടൈപ്പ് ചെയ്യാം.", "Microphone is blocked. Click the lock icon next to the address, set Microphone to Allow, then try again. You can type for now."],
  mic_missing: ["മൈക്ക് കണ്ടില്ല. ഒരു മൈക്രോഫോൺ ഘടിപ്പിക്കൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.", "No microphone found. Plug one in, or type."],
  mic_network: ["ബ്രൗസറിന്റെ ശബ്ദ തിരിച്ചറിയലിന് ഇന്റർനെറ്റ് വേണം (Chrome ഓഡിയോ Google-ലേക്ക് അയയ്ക്കുന്നു). ബന്ധം പരിശോധിക്കൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.", "Chrome's speech recognition needs internet (it sends the audio to Google). Check your connection, or type."],
  mic_nosupport: ["ഈ ബ്രൗസറിൽ ശബ്ദ തിരിച്ചറിയൽ ഇല്ല. Chrome അല്ലെങ്കിൽ Edge ഉപയോഗിക്കൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.", "This browser has no speech recognition. Use Chrome or Edge, or type."],
  acct_h2: ["അക്കൗണ്ട്", "Account"], logout_note: ["ഈ ഉപകരണത്തിൽ നിന്ന് പുറത്തുകടക്കും. നിങ്ങളുടെ ആവശ്യങ്ങൾ സൂക്ഷിച്ചിരിക്കും.", "Sign out on this device. Your cases stay saved."],
  tools_h: ["ഡെമോ ഉപകരണങ്ങൾ (മാതൃകാ പതിപ്പ്)", "Demo tools (prototype)"],
  reset_h: ["ഡെമോ ഡാറ്റ", "Demo data"], reset_note: ["ഈ അക്കൗണ്ടിലെ ആവശ്യങ്ങളും സംഭാഷണവും ആദ്യത്തെ അവസ്ഥയിലേക്ക് മാറ്റും. ലോഗിൻ നിലനിൽക്കും.", "Puts this account's cases and chat back to how they started. You stay signed in."],
  time_h: ["സമയം മുന്നോട്ട് ഓടിക്കാം", "Move time forward"],
  letter_official: ["ഔദ്യോഗിക കത്ത് (മലയാളം) - ഇതാണ് അയയ്ക്കുന്നത്", "Official letter (Malayalam) - this is what gets sent"],
  letter_meaning: ["ഇംഗ്ലീഷിൽ എന്താണ് പറയുന്നത് · അർത്ഥം മാത്രം, ഇത് അയയ്ക്കില്ല", "What this letter says in English · meaning only, not sent"],
  decide_to: ["ഇതിലേക്ക്", "To"], see_letter: ["മുഴുവൻ കത്തും കാണൂ", "See the whole letter"], share_copy: ["ഒരു പകർപ്പ് പങ്കിടാം", "Share a copy"],
  listen_h: ["കേൾക്കാം", "Listen"], kind_initial: ["ആദ്യ കത്ത്", "First letter"], kind_followup: ["ഓർമ്മപ്പെടുത്തൽ കത്ത്", "Follow-up letter"],
  kind_appeal: ["അപ്പീൽ", "Appeal"], tick_first: ["ആദ്യം ഈ ബോക്സിൽ ടിക്ക് ചെയ്യൂ, എന്നിട്ട് 'അയയ്ക്കൂ' പറയൂ.", "Tick this box first, then say yes."],
  sent_h: ["കത്ത് അയച്ചു · സിമുലേറ്റഡ്", "Letter sent · simulated"],
  no_audio: ["ശബ്ദം ലഭ്യമല്ല - എഴുത്ത് വായിക്കൂ", "Audio unavailable - please read the text"],
  type_now: ["ശബ്ദം പ്രവർത്തിക്കുന്നില്ല. ടൈപ്പ് ചെയ്യൂ.", "Speech is not working. Please type."],
  mic_retry: ["കേൾക്കാൻ കഴിഞ്ഞില്ല. മൈക്കിൽ വീണ്ടും തൊട്ട് പറയൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.", "I could not hear that. Tap the microphone and say it again, or type it."],
  try_demo: ["ഡെമോ പരീക്ഷിക്കൂ", "Try the demo"],
  acct_demo_short: ["ഡെമോ", "Demo"],
  fam_off_h: ["കുടുംബത്തെ അറിയിക്കുന്നത് ഓഫാണ്", "Family updates are off"],
  fam_off_t: ["കുടുംബത്തെ അറിയിക്കേണ്ട എന്നാണ് നിങ്ങൾ തീരുമാനിച്ചത്, അതിനാൽ ഇവിടെ കാണിക്കാൻ ഒന്നുമില്ല. എപ്പോൾ വേണമെങ്കിലും ഇത് ഓണാക്കാം.",
              "You chose not to keep family updated, so there is nothing to show here. You can turn it on at any time."],
  fam_on_btn: ["കുടുംബത്തെ അറിയിക്കാൻ തുടങ്ങൂ", "Turn on family updates"],
  clock_reset: ["പുതുതായി തുടങ്ങാം", "Start over"],
  letters_h: ["കത്തുകൾ", "Letters"], view_btn: ["കാണൂ", "View"], ls_sent: ["അയച്ചു", "Sent"], ls_draft: ["ഡ്രാഫ്റ്റ്", "Draft"],
  appr_self: ["പെൻഷൻകാരൻ തന്നെ അംഗീകരിച്ചു", "Approved by the pensioner"], appr_care: ["ഒരു സഹായി അംഗീകരിച്ചു (പെൻഷൻകാരൻ സമ്മതിക്കുന്നു എന്ന് ടിക്ക് ചെയ്ത്)", "Approved by a caregiver, who ticked that the pensioner agrees"],
  lk_initial: ["ആദ്യ കത്ത്", "First letter"], lk_followup: ["ഓർമ്മപ്പെടുത്തൽ കത്ത്", "Follow-up letter"], lk_appeal: ["അപ്പീൽ", "Appeal"],
  no_letters: ["ഇതുവരെ കത്തുകളില്ല.", "No letters yet."], signed_as: ["ലോഗിൻ ചെയ്തത്", "Signed in as"], demo_acct: ["ഡെമോ അക്കൗണ്ട്", "Demo account"],
  options_are: ["ഓപ്ഷനുകൾ:", "Your options are:"], or_more: ["ഇതൊന്നുമല്ലെങ്കിൽ കൂടുതൽ കാണാം.", "Or tap more to see others."],
  confirm_del: ["എല്ലാ വിവരങ്ങളും മായ്ക്കണോ?", "Erase all your data?"], restart: ["വീണ്ടും തുടങ്ങാം", "Start again"],
  help_btn: ["സഹായം", "Help"], help_h: ["സഹായം", "Help"], help_intro: ["വേണ്ടതിൽ തൊടൂ, അല്ലെങ്കിൽ അത് പറയൂ.", "Tap what you need, or say it."],
  need_help: ["സഹായം വേണോ?", "Need help?"], you_can_say: ["ഇപ്പോൾ ഇങ്ങനെ പറയാം:", "Right now you can say:"], say_lbl: ["പറയാം", "Say"],
  the_question: ["ചോദ്യം", "The question"], person_h: ["ആരോടെങ്കിലും സംസാരിക്കാം", "Talk to someone"],
  summary_h: ["നിങ്ങളുടെ ആവശ്യം, വായിച്ചു കേൾപ്പിക്കാനോ കാണിക്കാനോ", "Your case, to read out or show"], read_aloud: ["വായിച്ചു കേൾക്കാം", "Read aloud"],
  copy_btn: ["പകർത്തൂ", "Copy"], copied: ["പകർത്തി", "Copied"], copy_fail: ["പകർത്താൻ കഴിഞ്ഞില്ല; സ്ക്രീൻ കാണിച്ചാൽ മതി", "Could not copy; just show the screen"],
  screen_help_on: ["സ്ക്രീൻ വിശദീകരണം: ഓൺ", "Screen explanations: on"], screen_help_off: ["സ്ക്രീൻ വിശദീകരണം: ഓഫ്", "Screen explanations: off"],
  ai_h: ["AI മോഡൽ (ഡെമോ)", "AI model (demo)"],
  ai_note: ["ഓഫ് ആക്കിയാൽ, നിങ്ങളുടെ സംഭാഷണത്തിൽ AI മോഡൽ ഉപയോഗിക്കില്ല; നിയമങ്ങൾ മാത്രം മറുപടി പറയും. മോഡൽ ഇല്ലാതെയും ഇതേ കേസ് പൂർത്തിയാകുന്നത് കാണാം. മറ്റാരെയും ബാധിക്കില്ല.",
            "Off: your conversation does not use the AI model; only the word rules answer. You can see the same case finish without the model. Nobody else is affected."],
  ai_on: ["AI മോഡൽ: ഓൺ", "AI model: on"], ai_off: ["AI മോഡൽ: ഓഫ് (നിയമങ്ങൾ മാത്രം)", "AI model: off (rules only)"],
  ai_off_tag: ["നിയമങ്ങൾ മാത്രം · AI ഇല്ല", "Rules only · no AI"],
  improve_on: ["ആപ്പ് നന്നാക്കാൻ സഹായിക്കൽ: ഓൺ", "Help improve the app: on"], improve_off: ["ആപ്പ് നന്നാക്കാൻ സഹായിക്കൽ: ഓഫ്", "Help improve the app: off"],
  improve_note: ["ഓൺ ആണെങ്കിൽ, ആപ്പിന് മനസ്സിലാകാത്ത വാക്യങ്ങൾ മാത്രം, പേരുകളും അക്കങ്ങളും മാറ്റിയ ശേഷം, 90 ദിവസം സൂക്ഷിക്കും. ഒരാൾ അവ വായിച്ച് ആപ്പ് നന്നാക്കും. ഓഫ് ആക്കിയാൽ അവ ഉടൻ മായും.",
                 "On: only the sentences the app did not understand are kept, with names and numbers removed, for 90 days. A person reads them to improve the app. Turning it off erases them at once."],
  screen_help_note: ["ഓൺ ആണെങ്കിൽ ഓരോ സ്ക്രീനും എന്തിനാണെന്ന് പറയും. ഓഫ് ആണെങ്കിൽ പേര് മാത്രം.", "On: each screen says what it is for. Off: it says only its name."],
  who_h: ["ആരാണ് ഇത് ഉപയോഗിക്കുന്നത്?", "Who is using this?"],
  who_me: ["ഞാൻ തന്നെ", "Me"], who_me_d: ["പെൻഷൻ എനിക്കാണ്", "The pension is mine"],
  who_help: ["മറ്റൊരാളെ സഹായിക്കുന്നു", "I am helping someone"], who_help_d: ["അമ്മ, അച്ഛൻ, ബന്ധു അല്ലെങ്കിൽ അയൽക്കാർ", "A parent, relative or neighbour"],
  who_note: ["ഇത് പിന്നീട് മാറ്റാം.", "You can change this later."],
  tour_next: ["അടുത്തത്", "Next"], tour_done: ["തുടങ്ങാം", "Got it"], tour_skip: ["ഒഴിവാക്കൂ", "Skip"], tour_again: ["എങ്ങനെ ഉപയോഗിക്കാം: വീണ്ടും കാണിക്കൂ", "Show me around again"],
  cp_btn: ["ആശയം: വകുപ്പിന്റെ അനുമതിയോടെ ഫയൽ ചെയ്യുന്നത്", "Concept: filing with the department's approval"],
  cp_h: ["സർക്കാർ പോർട്ടൽ (ആശയം)", "Government portal (concept)"],
  cp_banner: ["ആശയം മാത്രം · ഇത് യഥാർത്ഥ സർക്കാർ സംവിധാനമല്ല · ഒന്നും എങ്ങോട്ടും അയയ്ക്കുന്നില്ല", "Concept only · not a real government system · nothing is sent anywhere"],
  cp_intro: ["വകുപ്പ് അനുമതി നൽകിയാൽ, നിങ്ങൾ പറഞ്ഞ വിവരങ്ങൾ വെച്ച് ആപ്പ് ഔദ്യോഗിക ഫോം പൂരിപ്പിക്കും. നിങ്ങൾ പരിശോധിച്ച് സമ്മതിച്ചാൽ മാത്രം സമർപ്പിക്കും.",
             "With the department's approval, the app would fill in the official form from what you told it. It is submitted only after you check it and say yes."],
  cp_form_h: ["പൂരിപ്പിച്ച ഫോം", "The form, filled in"], cp_filled: ["നിങ്ങളുടെ ഉത്തരങ്ങളിൽ നിന്ന്", "From your answers"],
  cp_f_name: ["അപേക്ഷകന്റെ പേര്", "Applicant's name"], cp_f_lb: ["തദ്ദേശ സ്ഥാപനം", "Local body"], cp_f_as: ["അപേക്ഷിക്കുന്നത്", "Applying as"],
  cp_self: ["സ്വന്തമായി", "Self"], cp_other: ["മറ്റൊരാൾക്ക് വേണ്ടി (സഹായി)", "For another person (caregiver)"],
  cp_f_pension: ["പെൻഷൻ", "Pension"], cp_f_office: ["ഓഫീസ്", "Office"], cp_f_issue: ["വിഷയം", "Subject"], cp_f_desc: ["വിവരണം", "Description"],
  cp_f_docs: ["ഒപ്പം ചേർക്കേണ്ട രേഖകൾ", "Documents to attach"],
  cp_ask: ["ഞാൻ ഫോം പൂരിപ്പിച്ചു. ഇത് സമർപ്പിക്കട്ടെ?", "I've filled in the form. Shall I submit it?"],
  cp_yes: ["അതെ, സമർപ്പിക്കൂ", "Yes, submit it"], cp_no: ["ഇപ്പോൾ വേണ്ട", "Not now"],
  cp_otp_h: ["ഒറ്റത്തവണ കോഡ്", "One-time code"],
  cp_otp_say: ["പെൻഷൻകാരന്റെ ഫോണിൽ ഒരു കോഡ് വരും. അത് ഇവിടെ എഴുതൂ. ഒരു OTP-യും ഒരിക്കലും ഉറക്കെ പറയരുത്, ആരോടും പറയരുത്.", "A code is sent to the pensioner's phone. Type it here. Never say an OTP aloud or tell it to anyone."],
  cp_otp_demo: ["ഡെമോ കോഡ് (യഥാർത്ഥ SMS അയയ്ക്കുന്നില്ല)", "Demo code (no real SMS is sent)"],
  cp_otp_note: ["യഥാർത്ഥ പതിപ്പിൽ ഈ കോഡ് നേരിട്ട് സർക്കാർ സംവിധാനത്തിലേക്ക് പോകും; ആപ്പ് അത് സൂക്ഷിക്കില്ല.", "In the real version the code goes straight to the government's system; the app never keeps it."],
  cp_otp_go: ["സ്ഥിരീകരിക്കൂ", "Confirm"], cp_otp_bad: ["ഈ കോഡ് ശരിയല്ല. വീണ്ടും നോക്കൂ.", "That code doesn't match. Please try again."],
  cp_done_h: ["സമർപ്പിച്ചു (ആശയം)", "Submitted (concept)"],
  cp_done_say: ["സമർപ്പിച്ചു. ഇതൊരു ആശയം മാത്രമാണ്; ഒന്നും അയച്ചിട്ടില്ല.", "Submitted. This is only a concept; nothing was sent."],
  cp_ref: ["ആശയ റഫറൻസ്, യഥാർത്ഥ സർക്കാർ നമ്പറല്ല", "Concept reference, not a real government number"],
  cp_done_note: ["യഥാർത്ഥ പതിപ്പിൽ ഈ നമ്പർ വകുപ്പിൽ നിന്ന് തിരികെ വരും, കേസിൽ സൂക്ഷിക്കും, പിന്നീടുള്ള കത്തുകളിൽ ചേർക്കും, കുടുംബത്തെ അറിയിക്കും. ഇപ്പോൾ ഇത് എവിടെയും സൂക്ഷിക്കുന്നില്ല.",
                 "In the real version this number would come back from the department, be saved to the case, quoted in later letters, and the family would be told. Right now it is not saved anywhere."],
  cp_close: ["അടയ്ക്കൂ", "Close"],
  filing_btn: ["സ്വയം ഫയൽ ചെയ്യാൻ", "File it yourself"], filing_h: ["സ്വയം ഫയൽ ചെയ്യാൻ", "File it yourself"],
  where_h: ["എവിടെ നൽകണം", "Where to file"], fields_h: ["ഈ ക്രമത്തിൽ പകർത്തൂ", "Copy these, in this order"],
  docs_h: ["കയ്യിൽ കരുതേണ്ടവ", "Keep these ready"], docs_note: ["ഓഫീസ് മറ്റു രേഖകളും ചോദിച്ചേക്കാം.", "The office may ask for others too."],
  ref_h: ["റഫറൻസ് നമ്പർ", "Reference number"], ref_ask: ["ഫയൽ ചെയ്തപ്പോൾ കിട്ടിയ നമ്പർ ഇവിടെ ചേർക്കൂ. ഞാൻ അതുവെച്ച് പിന്തുടരും.", "Add the number you got when you filed it. I will follow up with it."],
  ref_save: ["സൂക്ഷിക്കൂ", "Save"], ref_saved: ["സൂക്ഷിച്ച നമ്പർ", "Saved number"],
  ref_first: ["ആദ്യം കത്ത് ശരിയാണെന്ന് ഉറപ്പിക്കൂ; പിന്നെ ഫയൽ ചെയ്ത് നമ്പർ ഇവിടെ ചേർക്കാം.", "First approve the letter; then file it and add the number here."],
  sim_sent: ["ഈ ആപ്പ് ഇത് 'അയച്ചത്' ഒരു സിമുലേഷൻ മാത്രമാണ്. ശരിക്കും നൽകാൻ മുകളിലെ വഴി ഉപയോഗിക്കൂ, എന്നിട്ട് നമ്പർ ചേർക്കൂ.", "The app only 'sent' this as a simulation. To really file it, use the steps above, then add the number."],
  files_nothing: ["പെൻഷൻ സഹായി സർക്കാരിൽ ഒന്നും ഫയൽ ചെയ്യുന്നില്ല. നിങ്ങളോ സഹായിക്കുന്ന ആളോ ആണ് ഫയൽ ചെയ്യുന്നത്.", "Pension Sahayi files nothing with the government. You, or the person helping you, file it."],
  call_btn: ["1076 വിളിക്കൂ", "Call 1076"], not_linked: ["പെൻഷൻ സഹായി ഒരു മാതൃകയാണ്; ഈ ഓഫീസുകളുമായി ബന്ധിപ്പിച്ചിട്ടില്ല.", "Pension Sahayi is a prototype and is not connected to these offices."],
};
const STATUS = { Drafted: ["ഡ്രാഫ്റ്റ്", "Drafted"], Submitted: ["സമർപ്പിച്ചു", "Submitted"], Waiting: ["കാത്തിരിക്കുന്നു", "Waiting"],
  Escalated: ["അപ്പീൽ നൽകി", "Escalated"], Resolved: ["പരിഹരിച്ചു", "Resolved"] };
const ICON = { Drafted: "doc", Submitted: "send", Waiting: "hourglass", Escalated: "warn", Resolved: "check" };

const $ = (s, r = document) => r.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v; else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? "" : v);
  }
  kids.flat().forEach(c => n.append(c instanceof Node ? c : document.createTextNode(c ?? "")));
  return n;
};
/* Line icons in the design's one style (24px grid, rounded strokes); ic(name, size) returns an element that can sit in a button or a card. */
const ICONS = {
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3M8 21h8"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2.5"/>',
  mute: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M17 9l5 6M22 9l-5 6"/>',
  pause: '<path d="M8 5v14M16 5v14" style="stroke-width:3.2"/>', play: '<path d="M7 4.5l12.5 7.5L7 19.5z"/>',
  speaker: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>',
  pencil: '<path d="M4 20l1-4L16 5l3 3L8 19z"/><path d="M14 7l3 3"/>',
  bell: '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>',
  arrow: '<path d="M4 12h15M13 6l6 6-6 6"/>',
  doc: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
  hourglass: '<path d="M6 3h12M6 21h12M7 3c0 5 5 6 5 9s-5 4-5 9M17 3c0 5-5 6-5 9s5 4 5 9"/>',
  send: '<path d="M3 11l18-8-8 18-2-8z"/>',
  warn: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
  scale: '<path d="M12 4v16M7 20h10M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"/>',
  compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
  printer: '<path d="M7 9V3h10v6M7 17H4v-7h16v7h-3"/><rect x="7" y="14" width="10" height="7"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01"/>',
  logout: '<path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9"/>',
  reset: '<path d="M4 12a8 8 0 1 0 3-6.2M4 4v4h4"/>',
  home: '<path d="M3 11l9-8 9 8M5 10v10h14V10"/>',
  idcard: '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="11" r="2"/><path d="M6 16c.5-1.6 1.7-2.4 3-2.4s2.5.8 3 2.4M15 10h3M15 14h3"/>',
  pause: '<circle cx="12" cy="12" r="9"/><path d="M10 9v6M14 9v6"/>',
  megaphone: '<path d="M3 10v4h3l8 4V6L6 10zM18 9a4 4 0 0 1 0 6"/>',
  whatsapp: '<path d="M4 20l1.4-4.2A8 8 0 1 1 8.2 18.6z"/><path d="M9 9c0 3 3 6 6 6l1.2-1.4-2-1-1 .6c-1-.4-1.8-1.2-2.2-2.2l.6-1-1-2z"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
  phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  sparkle: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 16l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
  sliders: '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
  user: '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c0-3.6 3.1-6 7-6s7 2.4 7 6"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
};
const ic = (name, size = 22) => {
  const n = document.createElement("span"); n.className = "ico";
  n.innerHTML = `<svg class="i" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`; return n;
};
const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } },
                set(k, v) { try { localStorage.setItem(k, v); } catch {} }, del(k) { try { localStorage.removeItem(k); } catch {} } };

const visit = { get(k) { try { return sessionStorage.getItem(k); } catch { return null; } }, set(k, v) { try { sessionStorage.setItem(k, v); } catch {} } };
let account = store.get("acct") || "";                      // who is signed in: the last three digits of the number, or "demo"
let svMode = false;                                   // the header's voice-settings microphone is listening (see svHeard)
let lang = store.get("lang") || "ml", sid = store.get("sid"), token = store.get("token"), view = null, snap = {}, busy = false;
/* A demo account is throw-away: it lasts for this visit only. Coming back later (a new tab or browser session) starts at the home page, so a demo
   left over from last time is never mistaken for a new account. A real number stays signed in, so "your cases stay saved" holds. */
if (account === "demo" && !visit.get("demo")) { token = null; sid = null; }
try { if (token) document.getElementById("splash").hidden = true; } catch {}      // someone already signed in goes straight to the app, with no flash of the home page
const t = (k) => I[k][lang === "ml" ? 0 : 1];
const L = (o) => (o && (o[lang] ?? o.ml)) || "";
const authHeaders = () => (token ? { Authorization: "Bearer " + token } : {});
const api = async (path, body, method = "POST") => {
  const r = await fetch(path, { method, headers: { "Content-Type": "application/json", ...authHeaders() }, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) {
    const e = Object.assign(new Error(path), { status: r.status });
    try { e.body = await r.json(); } catch {}
    if (r.status === 401 && token && !path.startsWith("/api/auth/")) onAuthLost();
    throw e;
  }
  return r.json();
};
function onAuthLost() { token = null; wipePerson(); showLogin(); }
/* In-page pop-up that replaces the browser's confirm() / prompt(): same look as the rest of the app, in the chosen language.
   Resolves true/false for a question, or the typed text (or null) when `input` is given. */
function ask({ icon = "help", title, body = "", ok, cancel, danger = false, input = null, single = false }) {
  return new Promise(resolve => {
    const d = $("#dialog"), card = d.firstElementChild, inp = $("#dlgInput");
    const prevFocus = document.activeElement;
    card.classList.toggle("danger", danger);
    $("#dlgIcon").replaceChildren(ICONS[icon] ? ic(icon, 30) : icon); $("#dlgTitle").textContent = title || t("sure_h"); $("#dlgBody").textContent = body; $("#dlgBody").hidden = !body;
    $("#dlgOk").textContent = ok || t("ok"); $("#dlgCancel").textContent = cancel || t("cancel_btn");
    $("#dlgCancel").hidden = single; $(".modal-actions", d).classList.toggle("single", single);
    inp.hidden = input === null; inp.value = ""; if (input !== null) inp.placeholder = input;
    d.hidden = false; (input !== null ? inp : $("#dlgOk")).focus();
    const done = (v) => { d.hidden = true; $("#dlgOk").onclick = $("#dlgCancel").onclick = d.onkeydown = d.onclick = null; prevFocus?.focus?.(); resolve(v); };
    $("#dlgOk").onclick = () => done(input !== null ? inp.value.trim() || null : true);
    $("#dlgCancel").onclick = () => done(input !== null ? null : false);
    d.onclick = (e) => { if (e.target === d) done(input !== null ? null : false); };
    d.onkeydown = (e) => { if (e.key === "Escape") done(input !== null ? null : false); else if (e.key === "Enter" && input !== null) $("#dlgOk").click(); };
  });
}
function toast(msg, ms = 3500) { const n = $("#toast"); n.textContent = msg; n.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => n.hidden = true, ms); }

/* ------------------------------------------------------------ narration: every screen is spoken (Malayalam) */
const DIG_ML = ["പൂജ്യം", "ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്", "അഞ്ച്", "ആറ്", "ഏഴ്", "എട്ട്", "ഒമ്പത്"];
/* What to say aloud for a {ml, en} pair: the English line when the app is in English, otherwise Malayalam. */
const spoken = (o) => (lang === "en" && o.en) ? o.en : o.ml;
const digitsML = (d) => [...d].map(x => DIG_ML[+x] ?? x).join(", ");
const DIG_EN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
const digitsEN = (d) => [...d].map(x => DIG_EN[+x] ?? x).join(", ");        // "nine, zero, three ...": spelled out, because voices skip or garble lone digits
let narrationOn = store.get("narr") !== "off", gestured = false, queuedNarr = null, lastNarr = null;
const ev_target_is_lang = (e) => !!(e && e.target && e.target.closest && e.target.closest("[data-lang],.js-lang"));
/* Browsers only allow sound after a tap, so a screen shown before the first tap is spoken at the first tap. */
["pointerdown", "keydown", "touchstart"].forEach(name => addEventListener(name, (ev) => {
  if (gestured) return; gestured = true;
  // A first tap on a language button is answered by that button itself (it reads the page in the new language),
  // so do not start the old-language reading only to cut it off a moment later.
  const onLang = ev_target_is_lang(ev);
  if (queuedNarr) { const q = queuedNarr; queuedNarr = null; if (!onLang) speak(spoken(q)); }
}, true));
/* Demo mode (any demo account): the app talks less. Screens say only their name, so a demo on stage keeps moving. */
const demoMode = () => account === "demo";
/* Spoken help (Settings): on, each screen says what it is for; off, only its name. Off by default in a demo, which has to keep moving. */
const screenHelp = () => { const s = store.get("screenhelp"); return s ? s === "on" : !demoMode(); };
const both = (k) => ({ ml: I[k][0], en: I[k][1] });
function narrate(n) {
  if (!screenHelp() && n && n.short) n = n.short;
  lastNarr = n;
  if (!narrationOn) return Promise.resolve();
  if (!gestured) { queuedNarr = n; return Promise.resolve(); }
  return speak(spoken(n));
}
const N = {
  splash: () => ({ ml: "നമസ്കാരം. ഇത് പെൻഷൻ സഹായി. പെൻഷൻ കാര്യങ്ങളിൽ ഞാൻ സഹായിക്കും. ഭാഷ മാറ്റാൻ മുകളിലെ ബട്ടണുകൾ ഉപയോഗിക്കാം. തുടങ്ങാൻ 'തുടങ്ങാം' എന്ന ബട്ടണിൽ തൊടൂ.",
    en: "Hello. This is Pension Sahayi. I help with pension matters. Use the buttons to change the language. Tap Start to begin." }),
  phone: () => ({ ml: "ലോഗിൻ ചെയ്യാൻ നിങ്ങളുടെ മൊബൈൽ നമ്പർ നൽകൂ. പത്ത് അക്കം മതി, 91 വേണ്ട. മൈക്കിൽ തൊട്ട് നമ്പർ പറയാം, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യാം. നിങ്ങളെ തിരിച്ചറിയാൻ മാത്രം നമ്പറിന്റെ ഒരു സുരക്ഷിത രൂപം സൂക്ഷിക്കും.",
    en: "To sign in, tap the microphone and say your mobile number, or type it: ten digits, without 91. Only a scrambled form of the number is kept, to recognise you." }),
  confirm: (p) => ({ ml: `${digitsML(p)}. ഈ നമ്പർ ശരിയാണോ? മൈക്കിൽ തൊട്ട് ശരി എന്നോ അല്ല എന്നോ പറയാം, അല്ലെങ്കിൽ ബട്ടണിൽ തൊടാം.`,
    en: `${digitsEN(p)}. Is this number correct? Tap the microphone and say yes or no, or tap a button.` }),
  codeSms: () => ({ ml: "ഇത് ഒരു മാതൃകാ പതിപ്പാണ്, അതിനാൽ ശരിക്കുള്ള എസ്എംഎസ് പോകുന്നില്ല. ഏതെങ്കിലും ആറ് അക്കം നൽകിയാൽ മതി. മൈക്കിൽ തൊട്ട് പറയാം.",
    en: "This is a prototype, so no real SMS is sent. Say or type any six digits." }),
  demoWho: {
    fresh: { short: { ml: "ഡെമോ തുറന്നു.", en: "Demo open." }, ml: "ഇത് ഒരു ഡെമോ ആണ്. ഒരു ഉദാഹരണ പെൻഷൻകാരിയുടെ വിവരങ്ങൾ ഞാൻ നിറച്ചിട്ടുണ്ട്. പ്രശ്നം പറയൂ, അല്ലെങ്കിൽ താഴെയുള്ള ഒരു ബട്ടണിൽ തൊടൂ.", en: "This is a demo with an example pensioner. Tell me the problem, or tap one of the buttons below." },
    mary: { ml: "മേരിയുടെ ഡെമോ തുറന്നു. അവരുടെ കത്ത് അയച്ച് ദിവസങ്ങളായി.", en: "Mary's demo is open. Her letter was sent days ago." },
    rahul: { ml: "രാഹുലിന്റെ ഡെമോ തുറന്നു. അദ്ദേഹം അമ്മയ്ക്ക് വേണ്ടി സഹായിക്കുന്നു.", en: "Rahul's demo is open. He is helping his mother." },
    lakshmi: { ml: "ലക്ഷ്മിയുടെ ഡെമോ തുറന്നു. അവരുടെ പരാതി അപ്പീൽ വരെ എത്തി.", en: "Lakshmi's demo is open. Her complaint has reached an appeal." } },
  demoSheet: { ml: "ഒരാളെ തിരഞ്ഞെടുക്കൂ. തുടക്കം മുതൽ തുടങ്ങാം, അല്ലെങ്കിൽ മേരി, രാഹുൽ, ലക്ഷ്മി എന്നിവരിൽ ഒരാളെ തുറക്കാം. ലോഗിൻ വേണ്ട.", en: "Pick a person. You can start fresh, or open Mary, Rahul or Lakshmi, who already have history. No sign-in needed." },
  acct: { ml: "ഈ നമ്പർ നിറച്ചു. അടുത്തത് എന്നതിൽ തൊടൂ.", en: "Number filled in. Tap Next." },
  badPhone: { ml: "നമ്പർ ശരിയല്ല. പത്ത് അക്കം നൽകൂ.", en: "That number is not right. Enter ten digits." },
  noHear: { ml: "കേൾക്കാൻ കഴിഞ്ഞില്ല. മൈക്കിൽ തൊട്ട് വീണ്ടും പറയൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.", en: "I could not hear that. Tap the microphone and say it again, or type it." },
  yesNo: { ml: "ശരി എന്നോ അല്ല എന്നോ പറയൂ.", en: "Please say yes or no." },
  slow: { ml: "കുറച്ച് സെക്കൻഡ് കഴിഞ്ഞ് വീണ്ടും ശ്രമിക്കൂ.", en: "Please wait a few seconds and try again." },
  badCode: { ml: "ആറ് അക്കം നൽകൂ.", en: "Enter all six digits." },
  codeSent: (p) => ({ ml: `${digitsML(p.slice(-3))} എന്ന് അവസാനിക്കുന്ന നമ്പറിലേക്ക് ഒരു കോഡ് എസ്എംഎസ് ആയി അയച്ചു. ആറ് അക്കം പറയൂ, അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യൂ.`,
    en: `I sent a code by SMS to the number ending ${digitsEN(p.slice(-3))}. Say or type the six digits.` }),
  wrongCode: { ml: "ഈ കോഡ് ശരിയല്ല. എസ്എംഎസ് ഒന്നുകൂടി നോക്കി പറയൂ.", en: "That code is not right. Check the SMS and try again." },
  codeOld: { ml: "ഈ കോഡിന്റെ സമയം കഴിഞ്ഞു. 'കോഡ് വീണ്ടും അയയ്ക്കൂ' തൊടൂ.", en: "That code has expired. Tap 'Send the code again'." },
  codeTries: { ml: "പല തവണ തെറ്റി. പുതിയ കോഡ് ചോദിക്കൂ.", en: "Too many wrong tries. Ask for a new code." },
  smsWait: (n) => ({ ml: `${n} സെക്കൻഡ് കഴിഞ്ഞ് വീണ്ടും ചോദിക്കാം.`, en: `Please wait ${n} seconds before asking again.` }),
  smsLimit: { ml: "ഒരു മണിക്കൂറിൽ ഇത്രയും കോഡുകൾ മതി. പിന്നീട് ശ്രമിക്കൂ, അല്ലെങ്കിൽ ഡെമോ ഉപയോഗിക്കൂ.", en: "That is enough codes for this hour. Try later, or use the demo." },
  smsTrial: { ml: "ഈ നമ്പറിലേക്ക് ഇപ്പോൾ എസ്എംഎസ് അയയ്ക്കാൻ കഴിയില്ല (പരീക്ഷണ അക്കൗണ്ട്). ഒരു മാതൃകാ നമ്പറോ ഡെമോയോ ഉപയോഗിക്കൂ.",
              en: "I can't text this number yet (trial SMS account). Use an example number or the demo." },
  smsFail: { ml: "എസ്എംഎസ് അയയ്ക്കാൻ കഴിഞ്ഞില്ല. ഒന്നുകൂടി ശ്രമിക്കൂ, അല്ലെങ്കിൽ ഡെമോ ഉപയോഗിക്കൂ.", en: "The SMS could not be sent. Try again, or use the demo." },
  moreDigits: (d, n) => ({ ml: `${digitsML(d)}. ഇനി ${n} അക്കം കൂടി പറയൂ.`, en: `${digitsEN(d)}. Now say the other ${n} digits.` }),
  network: { ml: "ഇപ്പോൾ ബന്ധപ്പെടാൻ കഴിയുന്നില്ല. ഒന്നുകൂടി ശ്രമിക്കൂ.", en: "Cannot connect right now. Please try again." },
  welcome: { ml: "സ്വാഗതം. നമുക്ക് തുടങ്ങാം.", en: "Welcome. Let us begin." },
  who: { short: both("who_h"), ml: "ആരാണ് ഇത് ഉപയോഗിക്കുന്നത്? പെൻഷൻ നിങ്ങളുടേതാണെങ്കിൽ 'ഞാൻ തന്നെ' തൊടൂ. മറ്റൊരാളെ സഹായിക്കുകയാണെങ്കിൽ രണ്ടാമത്തേത് തൊടൂ.",
    en: "Who is using this? Tap 'Me' if the pension is yours, or the second one if you are helping someone." },
  welcomeBack: { ml: "വീണ്ടും സ്വാഗതം.", en: "Welcome back." },
  talk: { short: both("tab_talk"), ml: "ഇത് സംസാര സ്ക്രീൻ. മൈക്കിൽ തൊട്ട് സംസാരിക്കാം, അല്ലെങ്കിൽ താഴെ എഴുതാം.", en: "This is the talk screen. Tap the microphone to speak, or type below." },
  cases: (n) => ({ short: both("tab_cases"), ml: `ഇത് നിങ്ങളുടെ ആവശ്യങ്ങൾ. ഓരോ ആവശ്യത്തിന്റെയും അവസ്ഥ ഇവിടെ കാണാം. ${n ? n + " ആവശ്യങ്ങൾ ഉണ്ട്." : "ഇതുവരെ ആവശ്യങ്ങളില്ല."} താഴെ ഓർമ്മപ്പെടുത്തലുകൾ കാണാം. ലോഗൗട്ട്, വിവരങ്ങൾ മായ്ക്കൽ, ഡെമോ ഉപകരണങ്ങൾ എന്നിവ മുകളിലെ ക്രമീകരണങ്ങളിൽ ഉണ്ട്.`,
    en: `These are your cases. You can see the status of each one here. ${n ? n + " cases." : "No cases yet."} Below them are your reminders. Log out, delete my data and the demo tools are in Settings at the top.` }),
  familyOff: { short: both("tab_family"), ml: "കുടുംബത്തെ അറിയിക്കുന്നത് ഇപ്പോൾ ഓഫാണ്. വേണമെങ്കിൽ 'കുടുംബത്തെ അറിയിക്കാൻ തുടങ്ങൂ' എന്ന ബട്ടൺ തൊടൂ.",
    en: "Family updates are off. If you want them, tap 'Turn on family updates'." },
  family: { short: both("tab_family"), ml: "ഇത് കുടുംബത്തിന് ലഭിക്കുന്ന വാട്സ്ആപ്പ് സന്ദേശങ്ങളുടെ മാതൃകയാണ്. കുടുംബത്തിന് കത്ത് കാണാം, പക്ഷേ അനുമതി നൽകാൻ പെൻഷൻകാരന് മാത്രമേ കഴിയൂ.",
    en: "This shows the WhatsApp messages the family gets. They can see the letter, but only the pensioner can approve it." },
  langML: { ml: "ഭാഷ മലയാളം ആക്കി.", en: "Language set to Malayalam." }, langEN: { ml: "ഭാഷ ഇംഗ്ലീഷ് ആക്കി.", en: "Language set to English." },
  bigger: { ml: "അക്ഷരങ്ങൾ വലുതാക്കി.", en: "Text made bigger." }, smaller: { ml: "അക്ഷരങ്ങൾ ചെറുതാക്കി.", en: "Text made smaller." },
  loggedOut: { ml: "ലോഗൗട്ട് ചെയ്തു. വീണ്ടും വരൂ.", en: "Signed out. Come back soon." },
};

/* ------------------------------------------------------------ static text, size, language */
/* every on/off setting looks the same: its name on the left, a switch with the word On or Off on the right */
function sw(b, name, on, icon) {
  if (!b) return; b.classList.add("switch"); b.setAttribute("aria-pressed", String(on));
  b.replaceChildren(el("span", { class: "sw-name" }, icon ? ic(icon, 22) : "", t(name)),
    el("span", { class: "sw", "aria-hidden": "true" }, el("span", { class: "sw-word" }, t(on ? "on_lbl" : "off_lbl")), el("i")));
}
function applyStatic() {
  try { drawInstall(); } catch {}
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i]").forEach(n => n.textContent = t(n.dataset.i));
  document.querySelectorAll("[data-ph]").forEach(n => n.placeholder = t(n.dataset.ph));
  document.querySelectorAll(".x-btn").forEach(b => b.setAttribute("aria-label", t("close")));
  showAccount();
  document.querySelectorAll(".js-lang").forEach(b => b.textContent = lang === "ml" ? "EN" : "മല");
  document.querySelectorAll(".seg2 button[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  document.querySelectorAll("[data-theme-choice]").forEach(b => b.setAttribute("aria-pressed", b.dataset.themeChoice === themeChoice));
  document.querySelectorAll("[data-voice]").forEach(b => b.setAttribute("aria-pressed", b.dataset.voice === voiceGender));
  applyMotion(); applyTheme();        // their state words follow the language
  $("#splashText").textContent = view?.resumed ? t("resume_splash") : t("splash");
  $("#startLbl").textContent = t("start");
  document.querySelectorAll(".js-display").forEach(b => { b.setAttribute("aria-label", t("display")); b.title = t("display"); });
  $("#displayMenu").setAttribute("aria-label", t("display"));
  sw($("#voiceBtn"), "voice_name", narrationOn, "speaker");
  document.querySelectorAll(".js-voice").forEach(b => {      // the speaker button in the top bars: one tap silences the voice, another brings it back
    b.replaceChildren(ic(narrationOn ? "speaker" : "mute", 24)); b.setAttribute("aria-pressed", String(!narrationOn));
    b.setAttribute("aria-label", t(narrationOn ? "voice_mute" : "voice_unmute")); b.title = t(narrationOn ? "voice_mute" : "voice_unmute");
  });
  const sh = screenHelp();
  sw($("#screenHelpBtn"), "screen_help_name", sh, "help");
  const imp = !!snap.improve;
  sw($("#improveBtn"), "improve_name", imp); $("#improveBtn").disabled = !sid;
  $("#aiSet").hidden = !snap.ai; $("#aiOffTag").hidden = !snap.ai_off;
  sw($("#aiBtn"), "ai_name", !snap.ai_off); $("#aiBtn").disabled = !sid;
  if (!$("#login").hidden) { renderLoginText(); loginNote(); drawSlots(); if (loginErrN) $("#loginErr").textContent = L(loginErrN); }
  setMicState(micState);
}
/* Ten text sizes. The choice is saved in pixels ("fs"); an older saved choice was a position in the old five-size list, and is kept. */
const sizes = [14, 16, 18, 20, 22, 24, 28, 32, 36, 40], OLD_SIZES = [18, 20, 24, 28, 32];
const savedPx = +(store.get("fs") ?? OLD_SIZES[+(store.get("size") ?? 1)] ?? 20);
let sizeI = Math.max(0, sizes.indexOf(savedPx)); if (sizes[sizeI] !== savedPx) sizeI = sizes.indexOf(20);
const shown = (px) => Math.min(px, Math.max(32, innerWidth * 0.09));             // the same cap as html's font-size in style.css
function applySize() {
  sizeI = Math.min(sizes.length - 1, Math.max(0, sizeI));
  document.documentElement.style.setProperty("--fs", sizes[sizeI] + "px");
  document.documentElement.classList.toggle("big-text", sizes[sizeI] >= 28); store.set("fs", sizes[sizeI]); store.del("size");
  document.querySelectorAll(".js-size-down").forEach(b => { b.disabled = sizeI === 0; });               // greyed out at the ends
  document.querySelectorAll(".js-size-up").forEach(b => { b.disabled = sizeI === sizes.length - 1 || shown(sizes[sizeI + 1]) < shown(sizes[sizeI]) + 2; });      // under 2px more is no real step
}
addEventListener("resize", () => applySize());
document.querySelectorAll(".js-size-up").forEach(b => b.onclick = () => { if (b.disabled) return; sizeI++; applySize(); narrate(N.bigger); });
document.querySelectorAll(".js-size-down").forEach(b => b.onclick = () => {      // always a visible step: skip sizes this screen shows the same
  do sizeI--; while (sizeI > 0 && shown(sizes[sizeI]) > shown(sizes[sizeI + 1]) - 2);
  applySize(); narrate(N.smaller);
});
function toggleVoice() {
  narrationOn = !narrationOn; store.set("narr", narrationOn ? "on" : "off"); applyStatic();
  if (narrationOn) speak(t("voice_on"), { force: true }); else { stopPlayback(); toast(t("voice_off")); }
}
$("#voiceBtn").onclick = toggleVoice;
$("#screenHelpBtn").onclick = () => { store.set("screenhelp", screenHelp() ? "off" : "on"); applyStatic(); toast(t(screenHelp() ? "screen_help_on" : "screen_help_off")); };
document.querySelectorAll(".js-voice").forEach(b => b.onclick = toggleVoice);
$("#improveBtn").onclick = async () => {                   // opt-in: keep misread sentences (scrubbed) for review; off erases them
  if (!sid) return;
  try { const r = await api("/api/settings", { session_id: sid, improve: !snap.improve }); snap.improve = r.improve; applyStatic(); toast(t(r.improve ? "improve_on" : "improve_off")); }
  catch { toast(t("type_now")); }
};
$("#aiBtn").onclick = async () => {                       // demo switch: this person's conversation answered by the word rules only
  if (!sid) return;
  try { const r = await api("/api/settings", { session_id: sid, ai_off: !snap.ai_off }); snap.ai_off = r.ai_off; applyStatic(); toast(t(r.ai_off ? "ai_off" : "ai_on")); }
  catch { toast(t("type_now")); }
};
function setLang(l) {
  lang = l; store.set("lang", lang); applyStatic(); render(); renderCases(); renderFamily();
  // On the home or sign-in screen, switching language reads that screen again in the new language; elsewhere it just confirms.
  if (!$("#splash").hidden) narrate(N.splash());
  else if (!$("#login").hidden && curNarr) narrate(curNarr);
  else narrate(l === "ml" ? N.langML : N.langEN);
  if (sid) api("/api/settings", { session_id: sid, lang }).catch(() => {});
}
document.querySelectorAll(".js-lang").forEach(b => b.onclick = () => setLang(lang === "ml" ? "en" : "ml"));
document.querySelectorAll(".seg2 button[data-lang]").forEach(b => b.onclick = () => setLang(b.dataset.lang));
/* ---- settings: voice, theme, narration */
let themeChoice = store.get("theme") || "auto", voiceGender = store.get("voice") || "female";
let motionChoice = store.get("motion") || (matchMedia("(prefers-reduced-motion: reduce)").matches ? "off" : "on");
function applyTheme() {
  if (themeChoice === "auto") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = themeChoice;
  document.querySelectorAll("[data-theme-choice]").forEach(b => b.setAttribute("aria-pressed", b.dataset.themeChoice === themeChoice));
}
document.querySelectorAll("[data-theme-choice]").forEach(b => b.onclick = () => { themeChoice = b.dataset.themeChoice; store.set("theme", themeChoice); applyTheme(); });
document.querySelectorAll("[data-voice]").forEach(b => b.onclick = () => {
  voiceGender = b.dataset.voice; store.set("voice", voiceGender); applyStatic();
  speak(spoken({ ml: "ഇതാണ് എന്റെ ശബ്ദം. ഞാൻ നിങ്ങളെ സഹായിക്കാം.", en: "This is my voice. I am here to help you." }), { force: true });        // a short sample of the voice just chosen
});
$("#profileBtn").onclick = () => { applyStatic(); $("#settings").hidden = false; narrate({ short: both("settings_h"), ml: "ഇത് ക്രമീകരണങ്ങൾ. ശബ്ദം, രൂപം, ഭാഷ, ലോഗൗട്ട്, വിവരങ്ങൾ മായ്ക്കൽ, ഡെമോ ഉപകരണങ്ങൾ എന്നിവ ഇവിടെ ഉണ്ട്.", en: "These are the settings: voice, look, language, log out, delete my data and the demo tools." }); };
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#settings").hidden && $("#dialog").hidden) $("#settingsClose").click(); });
$("#settingsClose").onclick = () => { $("#settings").hidden = true; stopPlayback(); };
$("#settings").addEventListener("click", e => { if (e.target === $("#settings")) $("#settingsClose").click(); });      // a tap on the dimmed area outside the card closes it
/* the sun button flips between light and dark (from "auto" it flips away from whatever the device is showing); the full Auto / Light / Dark choice is in Settings */
applyTheme();
/* the motion switch (Settings > Look): stops or starts the moving pictures (the twinkling stars, the sun glow, the pulsing hints). It starts from the device's "reduce motion" setting. */
function applyMotion() {
  document.documentElement.dataset.motion = motionChoice;
  sw($("#motionBtn"), "dm_motion", motionChoice === "on", "sparkle");
}
document.querySelectorAll("#motionBtn").forEach(b => b.onclick = () => { motionChoice = motionChoice === "on" ? "off" : "on"; store.set("motion", motionChoice); applyMotion(); });
applyMotion();
/* the "Aa" button in either top bar opens a small Display menu (text size, light/dark, moving pictures) under it; a tap outside or Escape closes it */
function closeDisplay() { $("#displayMenu").hidden = true; document.querySelectorAll(".js-display").forEach(b => b.setAttribute("aria-expanded", "false")); }
document.querySelectorAll(".js-display").forEach(b => b.onclick = (e) => {
  e.stopPropagation();
  const m = $("#displayMenu"), open = m.hidden;
  closeDisplay();
  if (!open) return;
  const r = b.getBoundingClientRect();
  m.style.top = Math.round(r.bottom + 8) + "px";
  m.style.right = Math.max(8, Math.round(innerWidth - r.right)) + "px";
  m.hidden = false; b.setAttribute("aria-expanded", "true");
  const left = m.getBoundingClientRect().left;
  if (left < 8) m.style.right = Math.max(8, parseInt(m.style.right) - (8 - left)) + "px";      // never past the left edge of a narrow phone
});
document.addEventListener("click", e => { if (!$("#displayMenu").hidden && !e.target.closest("#displayMenu")) closeDisplay(); });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#displayMenu").hidden) closeDisplay(); });
addEventListener("resize", closeDisplay);
document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => {
  showTab(b.dataset.tab);
  if (b.dataset.tab === "portal") return;                // the portal guide speaks for itself once the page has loaded
  narrate(b.dataset.tab === "cases" ? casesNarr() : b.dataset.tab === "family" ? (snap.family ? N.family : N.familyOff) : N.talk);
});
const casesNarr = () => N.cases((snap.cases || []).filter(c => c.status !== "Resolved").length);
$("#casesListen").onclick = () => speak(spoken(casesNarr()), { force: true });
$("#familyListen").onclick = () => speak(spoken(snap.family ? N.family : N.familyOff), { force: true });
/* The bar with the microphone floats over the bottom of the page; keep the end of the page (the end of a letter!) clear of it. */
try { const mb = $("#micBar"); new ResizeObserver(() => document.documentElement.style.setProperty("--mic-h", (mb.offsetHeight + 24) + "px")).observe(mb); } catch {}
function showTab(name) {
  document.querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach(s => s.hidden = s.id !== "tab-" + name);
  document.body.dataset.tab = name;
  $("#micBar").hidden = name !== "talk" && name !== "portal";          // on the Portal tab the microphone talks to the portal guide
  if (name === "portal") openPortal();
}

/* ------------------------------------------------------------ server round trips */
/* ---- chat log: kept only in this browser (never sent to storage on the server) ---- */
let chatLog = [], lastN = -1;
const logKey = () => "chat:" + sid;
function shortDate(d) { if (!d) return ""; const [y, m, dd] = d.iso.split("-"); return `${dd}/${m}/${y}`; }
function loadLog() { try { chatLog = JSON.parse(store.get(logKey()) || "[]"); } catch { chatLog = []; } lastN = chatLog.length ? (+store.get(logKey() + ":n") || -1) : -1; }
function saveLog() { chatLog = chatLog.slice(-40); store.set(logKey(), JSON.stringify(chatLog)); store.set(logKey() + ":n", String(lastN)); }
function addUser(text) { if (text) { chatLog.push({ role: "user", text }); saveLog(); } }
/* What a tap says in the chat: the button's own words, so the conversation reads like the person said it. */
function sayLabel(payload, label) {
  if (label) return label;
  if (payload.text) return payload.text;
  if (payload.action === "answer") return t(payload.value === "yes" ? "yes" : payload.value === "no" ? "no" : "change");
  if (payload.action === "back") return t("back");
  return "";
}
function addApp(v) {
  if (!v || v.deleted || v.n === lastN) return;
  lastN = v.n;
  const prev = chatLog[chatLog.length - 1];
  const letter = v.ui?.kind === "letter" && !v.short;          // a short re-ask keeps its own words (and the letter is not read again)
  // For a letter the chat shows a short line (the letter itself is in the card below); a "Done: ..." notice from an edit is kept in it.
  const nt = letter && v.notice ? v.notice : null;
  chatLog.push({ role: "app", ml: letter ? (nt ? nt.ml + " " : "") + "കത്ത് തയ്യാറായി. ഇത് അയയ്ക്കട്ടെ? 'ശരി', 'മാറ്റണം', അല്ലെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ." : v.reply.ml,
                 en: letter ? (nt ? nt.en + " " : "") + "The letter is ready, with its English meaning below. Shall I send it? Say 'yes', 'change' or 'no'." : v.reply.en });
  const cur = chatLog[chatLog.length - 1];
  if (prev && prev.role === "app" && prev.ml === cur.ml && prev.en === cur.en) chatLog.pop();      // the same words twice in a row: keep one
  saveLog();
}
function recentForServer() { return chatLog.slice(-6).map(m => ({ role: m.role === "user" ? "user" : "assistant", text: m.role === "user" ? m.text : m.ml })); }
function renderChat() {
  const box = $("#chat"); box.replaceChildren();
  const lastApp = chatLog.map(m => m.role === "app" && !m.news ? "app" : "").lastIndexOf("app");     // news from family is not "the latest reply"
  chatLog.forEach((m, i) => {
    if (m.role === "user") return box.append(el("div", { class: "bubble user" }, m.text));
    // every reply has its own Listen chip; the latest one reads the letter (or the reply with its options), as the old Replay button did
    const say = el("button", { class: "say-chip", type: "button", onclick: () => i === lastApp ? replayLatest() : speak(spoken(m), { force: true }) },
      ic("play", 18), el("span", {}, t("listen")));
    box.append(el("div", { class: "bubble app" + (m.news ? " news" : "") + (i === lastApp && i === chatLog.length - 1 ? " latest" : "") }, el("span", {}, lang === "ml" ? m.ml : m.en), say));
  });
  $("#audioNote").textContent = lang === "en" ? "🔊 Spoken in Malayalam" : "";
  requestAnimationFrame(scrollToNow);
}
/* After each reply, show what matters now at the top: a refused tick, the "sent" receipt, the letter decision, or else the latest reply
   (with its buttons under it), instead of scrolling the question and the letter out of sight. */
function scrollToNow() {
  const target = $("#ui .tick.need") || $("#ui .receipt") || $("#ui .decide") || [...document.querySelectorAll("#chat .bubble.app:not(.news)")].pop() || $("#ui");
  target?.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

function takeResponse(r) {
  if (r.view) {             // an answer the app could not use (the server counts them): offer help; after two in a row, offer more
    view = r.view; const f = view.fails || 0;
    needHelp = f > lastFails ? Math.min(2, f) : 0; lastFails = f;
  }
  if (r.cases) snap = r;
  renderCases(); renderFamily();
}
async function turn(payload, { speakReply = true, label = "" } = {}) {
  if (payload.text && !busy) { const h = helpIntent(payload.text); if (h) return runHelp(h); }
  if (payload.text && !busy && document.body.dataset.tab === "portal" && portalCommand(payload.text)) { $("#typeInput").value = ""; return; }      // "voice off", "bigger text", "talk to someone"...: done here, at once
  if (busy) return; busy = true; setMicState("thinking");
  try {
    stopPlayback();
    addUser(sayLabel(payload, label));
    const who = view?.stage === "consent" ? store.get("who") : null;          // the home screen's "Who is using this?", given with the consent
    const r = await api("/api/turn", { session_id: sid, ...payload, ...(who ? { who } : {}), ...(payload.text ? { recent: recentForServer().slice(0, -1) } : {}) });
    if (who && r.view?.stage !== "consent") store.del("who");
    if (r.view?.deleted) { store.del("chat:" + sid); store.del("sid"); store.del("token"); token = null; sid = null; chatLog = []; view = r.view; chatLog.push({ role: "app", ml: view.reply.ml, en: view.reply.en }); render(); await speak(L(view.reply)); showRestart(); return; }
    takeResponse(r); addApp(view); render(); if (speakReply) speakView(view);
  } catch (e) {
    if (e.status === 404) { store.del("sid"); sid = null; await boot(); return; }
    if (e.status === 429) toast(L(N.slow));
    else if (!e.status || e.status >= 500) toast(L(N.network));        // server or connection problem: say so, not "speech is not working"
    else toast(t("type_now"));
    openType();
  } finally { busy = false; setMicState(micState === "thinking" ? "idle" : micState); }
}
function showRestart() {
  $("#ui").replaceChildren(el("button", { class: "btn primary xl", onclick: () => location.reload() }, t("restart")));
}

/* ------------------------------------------------------------ rendering the talk tab */
function render() {
  if (!view) return;
  renderChat(); renderSaved(); renderPending(); renderLetter(); renderUI(); placesFor(view);
}
function pill(c, onedit) {
  return el("div", { class: "chip" },
    el("div", {}, el("small", {}, L(c.label)), L(c.value)),
    el("button", { class: "edit", "aria-label": t("edit"), onclick: onedit }, ic("pencil", 20)));
}
function renderSaved() {
  const box = $("#saved"); box.replaceChildren();
  (view.saved || []).forEach(c => box.append(pill(c, () => openEdit(c, v => turn({ action: "edit_saved", field: c.field, value: v })))));
}
function renderPending() {
  const b = $("#pendingBar");
  const attn = (snap.attention || []).length;
  b.hidden = !((view.pending > 0 || attn > 0) && view.stage === "idle");
  if (view.pending > 0) b.replaceChildren(el("b", {}, ic("bell", 22), t("pending") + (view.pending > 1 ? ` (${view.pending})` : "")),
    el("button", { class: "btn primary", onclick: () => turn({ action: "next_proposal" }) }, t("hear")));
  else b.replaceChildren(el("b", {}, ic("bell", 22), `${attn} ${t("attn")}`), el("button", { class: "btn primary", onclick: () => showTab("cases") }, t("see")));      // something on the Cases page needs the person
}
/* The letter is always written in Malayalam (it goes to a Kerala office). Anyone who cannot read it gets the same letter in
   English: open by default when the app is in English, one tap away when it is in Malayalam. */
const letterLines = (text) => text.split("\n").map((ln, i) => el("div", { class: "ln", "data-ln": i }, ln || "\u00a0"));   // one element per line, so the line being read can be lit up
const STEP_NAME = [["ഒന്നാം അപ്പീൽ", "First appeal"], ["രണ്ടാം അപ്പീൽ", "Second appeal"], ["റിവിഷൻ ഹർജി", "Revision petition"]];
const stepName = (n) => (STEP_NAME[Math.min(Math.max(n, 1), 3) - 1] || STEP_NAME[0])[lang === "ml" ? 0 : 1];
function levelPill(Lt) {
  if (Lt.route === "rejection") return el("span", { class: "pill" }, lang === "ml" ? "കളക്ടർക്ക് അപ്പീൽ" : "Collector appeal");
  const n = Lt.level || 0; if (!n) return "";
  return el("span", { class: "pill" }, stepName(n));
}
function letterBlocks(L, id = "letterBody", head = false) {
  const paper = el("div", { class: "letter", id, "data-blk": "ml" }, ...letterLines(L.body));
  const official = head ? el("div", { class: "sheet" }, el("div", { class: "sheet-head" },
    el("span", {}, ic("mail", 18), t("letter_h") + " · " + t("sim")), levelPill(L)), paper) : paper;
  if (!L.body_en) return [official];
  const meaning = el("details", { class: "letter-en", open: lang === "en" || innerWidth >= 1100 },
    el("summary", {}, el("b", {}, t("letter_meaning"))), el("div", { class: "letter", "data-blk": "en" }, ...letterLines(L.body_en)));
  return lang === "en" ? [meaning, el("div", { class: "note" }, t("letter_official")), official] : [official, meaning];
}
/* Take the letter out of the app: print / save as PDF (the Malayalam letter, then its English meaning on a separate page), or share its
   text on WhatsApp through a plain wa.me link (opens the person's own WhatsApp; nothing is sent by this app). */
function printLetter(L) {
  document.getElementById("printArea")?.remove();
  const area = el("div", { id: "printArea" },
    el("div", { class: "pp-note" }, t("print_official")), el("div", { class: "letter" }, L.body),
    ...(L.body_en ? [el("div", { class: "pp-break" }), el("div", { class: "pp-note" }, t("print_meaning")), el("div", { class: "letter" }, L.body_en)] : []),
    el("div", { class: "pp-foot" }, t("print_foot")));
  document.body.append(area); document.body.classList.add("printing");
  const clean = () => { document.body.classList.remove("printing"); area.remove(); removeEventListener("afterprint", clean); };
  addEventListener("afterprint", clean); setTimeout(() => window.print(), 50);
}
function whatsappLetter(L) {
  const intro = lang === "ml" ? "പെൻഷൻ സഹായിയിൽ തയ്യാറാക്കിയ കത്ത്:" : "A letter drafted with Pension Sahayi:";
  const text = [intro, "", ...(L.body_en ? [t("letter_meaning").replace("🌐 ", ""), L.body_en, "", "---", ""] : []), t("print_official"), L.body].join("\n");
  window.open("https://wa.me/?text=" + encodeURIComponent(text), "_blank", "noopener");
}
function renderLetter() {
  const box = $("#letterBox"); box.replaceChildren();
  const u = view.ui;
  if (!u || !u.letter || (u.kind !== "letter" && !u.show_letter)) return;       // the letter stays on screen while the person says what to change
  box.append(el("div", { class: "letter-wrap" },
    ...letterBlocks(u.letter, "letterBody", true),
    u.letter.flag_note ? el("div", { class: "card" }, ic("warn", 20), " " + u.letter.flag_note) : ""));
}
/* Tap-only path: the six situations are always on the screen when nothing is being asked, so nobody has to know what to say. */
/* Local-body autocomplete: whenever the app asks for the panchayat / municipality / corporation, typing shows Kerala's real names. */
let placeTimer = null;
function bindPlaces(input) {
  if (input.dataset.places) return; input.dataset.places = "1";
  input.addEventListener("input", () => {
    clearTimeout(placeTimer);
    placeTimer = setTimeout(async () => {
      const q = input.value.trim(); if (!input.getAttribute("list") || q.length < 2) return;
      try {
        const r = await (await fetch("/api/places?q=" + encodeURIComponent(q))).json();
        $("#placeList").replaceChildren(...(r.results || []).map(x => el("option", { value: lang === "ml" ? x.ml : x.en })));
      } catch {}
    }, 150);
  });
}
function placesFor(view) {
  const f = view?.ui?.field || view?.ui?.chip?.field;
  const inp = $("#typeInput"); bindPlaces(inp);
  if (f === "local_body") inp.setAttribute("list", "placeList"); else inp.removeAttribute("list");
  if (f === "family_phone") inp.setAttribute("inputmode", "tel"); else inp.removeAttribute("inputmode");       // a phone keypad for the family number
}
const SITUATIONS = [
  ["pension_stopped", "pause", "എന്റെ പെൻഷൻ നിന്നു", "My pension stopped"], ["mustering_due", "idcard", "മസ്റ്ററിംഗ് ചെയ്യണം", "Mustering is due"],
  ["doorstep_ended", "home", "വീട്ടിൽ എത്തിക്കുന്നത് നിന്നു", "Home delivery ended"], ["document_due", "doc", "ഒരു രേഖ സമർപ്പിക്കണം", "A document is due"],
  ["pension_check", "help", "പെൻഷൻ വന്നോ?", "Has my pension come?"], ["complaint", "megaphone", "പരാതി നൽകണം", "Make a complaint"]];
function situationCards() {
  return el("div", { class: "situations" }, el("div", { class: "note" }, t("sit_h")), el("div", { class: "cards" }, SITUATIONS.map(([v, icon, ml, en]) =>
    el("button", { class: "card", type: "button", onclick: () => turn({ action: "pick", value: v }, { label: lang === "ml" ? ml : en }) },
       el("span", { "aria-hidden": "true", class: "sit-icon" }, ic(icon, 26)), lang === "ml" ? ml : en))));
}
function renderUI() {
  const box = $("#ui"); box.replaceChildren(); $("#editBox").hidden = true;
  const u = view.ui || { kind: "none" };
  const say = (label, payload, o = {}) => () => turn(payload, { label, ...o });
  const yn = (yesLbl, noLbl) => el("div", { class: "yesno" },
    el("button", { class: "btn primary", onclick: say(yesLbl, { action: "answer", value: "yes" }) }, yesLbl),
    el("button", { class: "btn", onclick: say(noLbl, { action: "answer", value: "no" }) }, noLbl));
  const backBtn = () => el("button", { class: "btn ghost backbtn", onclick: say(t("back"), { action: "back" }) }, t("back"));
  if (view.progress) {                                  // "Question 3 of 6": how far through this problem's questions
    const { n, of } = view.progress, bar = el("i");
    bar.style.width = Math.round(100 * n / of) + "%";
    box.append(el("div", { class: "q-progress", role: "status" }, el("span", {}, lang === "ml" ? `ചോദ്യം ${n} / ${of}` : `Question ${n} of ${of}`), el("span", { class: "q-bar", "aria-hidden": "true" }, bar)));
  }
  if (view.reference && view.stage === "idle") box.append(receipt(view));                 // "sent": the receipt comes first, the next problem after it
  if (view.stage === "idle" && u.kind === "idle" && !u.checklist) box.append(situationCards());
  if (u.kind === "yesno") box.append(yn(u.yes ? L(u.yes) : t("yes"), u.no ? L(u.no) : t("no")));
  if (view.stage === "consent") box.append(el("a", { class: "privacy-link", href: "/privacy" + (lang === "en" ? "#en" : "") }, ic("link", 20), t("consent_more")));
  if (u.filing) box.append(el("button", { class: "btn", onclick: () => openFiling(u.filing) }, ic("send", 22), t("filing_btn")));
  if (u.link) box.append(el("a", { class: "btn", href: u.link, target: "_blank", rel: "noopener" }, ic("link", 20), "welfarepension.lsgkerala.gov.in"));
  if (u.kind === "confirm") {
    const c = u.chip;
    box.append(pill(c, () => openEdit(c, v => turn({ action: "edit", value: v }, { label: t("edit") + ": " + v }))), yn(t("yes"), t("no")));
  }
  if (u.kind === "ask") {
    if (u.choices) box.append(el("div", { class: "cards" }, u.choices.map(ch =>
      el("button", { class: "card", onclick: say(L(ch), { action: "pick", value: ch.value }) }, L(ch)))));
    if (u.options) box.append(optionList(u));
    if (u.dontknow) box.append(el("button", { class: "btn", onclick: say(t("dont_know"), { text: "അറിയില്ല" }, {}) }, t("dont_know")));
    if (u.optional) box.append(el("button", { class: "btn", onclick: say(t("skip"), { text: "അറിയില്ല" }) }, t("skip")));
    (u.buttons || []).forEach(b => box.append(el("button", { class: "btn", onclick: say(L(b), b.value === "later" ? { action: "later" } : { action: "pick", value: b.value }) }, L(b))));
    if (u.input === "date" && (u.fallback || u.force_text)) {
      const d = el("input", { type: "date", "aria-label": "date", min: "1900-01-01", ...(u.field && /^dob/.test(u.field) ? { max: new Date().toISOString().slice(0, 10) } : {}) });
      box.append(el("div", { class: "row wrap" }, d, el("button", { class: "btn primary", onclick: () => d.value && turn({ text: d.value }) }, t("send"))));
    }
    if (u.other) setTimeout(openType, 50);
  }
  if (u.kind === "cards") box.append(el("div", { class: "cards" }, u.cards.map(c =>
    el("button", { class: "card", onclick: say(L(c), { action: "pick", value: c.value }) }, L(c)))));
  if (u.kind === "buttons") (u.buttons || []).forEach(b => box.append(el("button", { class: "btn primary xl", onclick: say(L(b), { action: "pick", value: b.value }) }, L(b))));
  if (u.kind === "letter") {
    // The letter is on the screen above. Here: what it is and where it goes, then the decision (Yes, Change, No), then listening, then copies.
    const Lt = u.letter, kind = Lt.kind === "followup" ? t("kind_followup") : Lt.kind === "appeal" || Lt.level ? (Lt.level ? stepName(Lt.level) : t("kind_appeal")) : t("kind_initial");
    box.append(el("div", { class: "decide" },
      el("div", { class: "decide-top" }, el("span", { class: "decide-kind" }, ic("mail", 20), kind), el("span", { class: "tag" }, t("sim"))),
      Lt.to ? el("div", { class: "decide-to" }, el("small", {}, t("decide_to")), el("b", {}, Lt.to)) : "",
      el("button", { class: "linkbtn", type: "button", onclick: () => $("#letterBox").scrollIntoView({ block: "start", behavior: "smooth" }) }, ic("doc", 18), t("see_letter"))));
    if (u.needs_tick) box.append(el("label", { class: "tick" + (u.tick_needed ? " need" : "") },
      el("input", { type: "checkbox", checked: !!u.ticked, onchange: e => turn({ action: "tick", value: e.target.checked }, { speakReply: false, label: e.target.checked ? "✔ " + t("tick") : "" }) }),
      el("span", {}, t("tick"), u.tick_needed ? el("small", { class: "tick-msg", role: "alert" }, ic("warn", 18), t("tick_first")) : "")));
    box.append(el("div", { class: "yesno" },
      el("button", { class: "btn primary", onclick: say(t("send_yes"), { action: "answer", value: "yes" }) }, t("send_yes")),
      el("button", { class: "btn", onclick: say(t("change"), { action: "answer", value: "change" }) }, t("change"))),
      el("button", { class: "btn danger", onclick: say(t("cancel"), { action: "answer", value: "no" }) }, t("cancel")),
      Lt.read ? el("div", { class: "tools-row listen-row", role: "group", "aria-label": t("listen_h") },
        el("button", { class: "chipbtn", type: "button", onclick: () => readLetter(view, { force: true }) }, ic("speaker", 20), t("read_again")),
        el("button", { class: "chipbtn", type: "button", onclick: () => readLetter(view, { force: true, slow: true }) }, ic("clock", 20), t("read_slow"))) : "",
      el("details", { class: "share" }, el("summary", { class: "chipbtn" }, ic("link", 20), t("share_copy")),
        el("div", { class: "tools-row" },
          el("button", { class: "chipbtn", type: "button", onclick: () => printLetter(Lt) }, ic("printer", 20), t("print_btn")),
          el("button", { class: "chipbtn", type: "button", onclick: () => whatsappLetter(Lt) }, ic("whatsapp", 20), t("wa_btn")))),
      backBtn());
  }
  if (u.kind !== "letter" && ["ask", "confirm", "letter_offer", "same_person", "letter_review", "letter_change", "classify_confirm", "cards",
       "case_pick", "case_confirm", "check_steps", "next_steps", "guide_steps"].includes(view.stage)) box.append(backBtn());
  if (view.reference && view.stage !== "idle") box.append(refCard(view.reference));
  renderNeedHelp();
}
/* A pick-list: five at a time. "None of these" shows the next five; the last page ends with "Other". For the local body it first
   asks the district, then lists the places in it. */
function optionList(u) {
  const o = u.options, say = (label, payload) => () => turn(payload, { label });
  const wrap = el("div", { class: "opts" });
  if (u.field === "local_body" && o.stage === "body") wrap.append(el("button", { class: "btn ghost backbtn", onclick: say(t("back_districts"), { action: "pick", value: "__back" }) }, t("back_districts")));
  wrap.append(el("div", { class: "opts-h" }, t("pick_h") + (o.total > 5 ? ` (${o.page * 5 + 1}-${Math.min(o.total, o.page * 5 + o.items.length)} / ${o.total})` : "")));
  o.items.forEach(it => wrap.append(el("button", { class: "opt", onclick: say(L(it), { action: "pick", value: it.value }) }, L(it))));
  if (o.more) wrap.append(el("button", { class: "opt more", onclick: say(t("more_opts"), { action: "pick", value: "__more" }) }, t("more_opts")));
  if (o.other) wrap.append(el("button", { class: "opt other", onclick: say(t("other_opt"), { action: "pick", value: "__other" }) }, t("other_opt")));
  return wrap;
}
/* The app's own case ID (APP-LOCAL-...) is not a government reference and is labelled so; a real acknowledgement entered by the person is a "Reference". */
const isInternalRef = (r) => /^APP-LOCAL-/.test(r || "");
const refLabel = (r) => t(isInternalRef(r) ? "case_id" : "ref");
/* The receipt after a letter is sent: the case ID, simulated, and what happens next (the reply's own words), so there is something on
   the screen to show the family, not only a sentence that was spoken and scrolled away. */
const receipt = (v) => el("div", { class: "receipt", role: "status" },
  el("div", { class: "receipt-h" }, el("span", { class: "receipt-ok", "aria-hidden": "true" }, ic("check", 22)), el("b", {}, t("sent_h"))),
  el("div", { class: "receipt-id" }, el("small", {}, refLabel(v.reference)), el("b", {}, v.reference)),
  el("p", {}, L(v.reply)));
const refCard = (r) => el("div", { class: "card" }, isInternalRef(r) ? el("span", { class: "tag" }, t("sim")) : "", isInternalRef(r) ? " " : "", refLabel(r) + ": ", el("b", {}, r));
function openEdit(c, onsave) {
  const box = $("#editBox"); box.hidden = false;
  let inp;
  if (c.input === "choice" && c.choices) {
    inp = el("select", {}, c.choices.map(o => el("option", { value: o.value }, L(o))));
  } else inp = el("input", { type: c.input === "date" ? "date" : "text", "aria-label": L(c.label) });
  if (c.field === "local_body") { bindPlaces(inp); inp.setAttribute("list", "placeList"); }
  box.replaceChildren(el("b", {}, L(c.label)), inp,
    el("div", { class: "row wrap" },
      el("button", { class: "btn primary", onclick: () => { if (inp.value) { box.hidden = true; onsave(inp.value); } } }, t("save")),
      el("button", { class: "btn", onclick: () => box.hidden = true }, "✕")));
  inp.focus();
}
function openType() { $("#typeInput").focus({ preventScroll: true }); }
$("#typeForm").onsubmit = (e) => { e.preventDefault(); const v = $("#typeInput").value.trim(); if (!v) return; $("#typeInput").value = ""; $("#heard").textContent = ""; turn({ text: v }); };
function replayLatest() { const last = [...chatLog].reverse().find(m => m.role !== "user"); if (view?.ui?.kind === "letter") readLetter(view, { force: true }); else if (last) speak(withOptions(spoken(last), view), { force: true }); }

/* ------------------------------------------------------------ cases / reminders / demo controls */
/* Every letter of a case (sent or draft) can be read again: a row with its kind, date and state, and a viewer with the Malayalam letter, its English meaning,
   read-aloud, print and WhatsApp. A draft also gets "Review draft". */
const letterKind = (l) => l.kind === "appeal" ? (l.route === "rejection" ? (lang === "ml" ? "കളക്ടർക്ക് അപ്പീൽ" : "Collector appeal") : (l.level ? stepName(l.level) : t("lk_appeal"))) : t(l.kind === "followup" ? "lk_followup" : "lk_initial");
function letterRow(l, caseTitle) {
  const sent = l.status === "sent";
  return el("div", { class: "lrow" }, ic("mail", 22),
    el("div", { class: "lrow-t" }, el("b", {}, letterKind(l)), el("small", {}, (caseTitle ? caseTitle + " · " : "") + (l.date ? shortDate(l.date) : ""))),
    el("span", { class: "status " + (sent ? "st-Submitted" : "st-Waiting") }, t(sent ? "ls_sent" : "ls_draft")),
    el("button", { class: "btn", type: "button", onclick: () => openLetterSheet(l, caseTitle) }, t("view_btn")));
}
function openLetterSheet(l, caseTitle) {
  const sent = l.status === "sent";
  $("#letterSheetTitle").textContent = letterKind(l);
  $("#letterSheetBody").replaceChildren(
    ...(caseTitle ? [el("div", { class: "note" }, caseTitle + (l.reference ? " · " + refLabel(l.reference) + ": " + l.reference : ""))] : []),
    ...(l.approved ? [el("div", { class: "note appr" }, t(l.approved.by === "caregiver" ? "appr_care" : "appr_self") + " · " + shortDate(l.approved))] : []),
    ...letterBlocks(l, "sheetLetter", true),
    el("div", { class: "tools-row" },
      el("button", { class: "chipbtn", type: "button", onclick: () => speak(lang === "en" && l.body_en ? l.body_en : l.body, { force: true }) }, ic("speaker", 20), t("read_again")),
      el("button", { class: "chipbtn", type: "button", onclick: () => printLetter(l) }, ic("printer", 20), t("print_btn")),
      el("button", { class: "chipbtn", type: "button", onclick: () => whatsappLetter(l) }, ic("whatsapp", 20), t("wa_btn"))),
    ...(sent ? [] : [el("button", { class: "btn primary xl", type: "button", onclick: () => { closeLetterSheet(); showTab("talk"); turn({ action: "open_letter", letter_id: l.id }, { label: t("view_btn") + ": " + letterKind(l) }); } }, ic("doc", 22), (lang === "ml" ? "ഡ്രാഫ്റ്റ് നോക്കൂ" : "Review draft"))]));
  $("#letterSheet").hidden = false; $("#letterSheetBody").scrollTop = 0;
}
function closeLetterSheet() { $("#letterSheet").hidden = true; stopPlayback(); }
$("#letterSheetClose").onclick = closeLetterSheet;
$("#letterSheet").addEventListener("click", e => { if (e.target === $("#letterSheet")) closeLetterSheet(); });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#letterSheet").hidden && $("#dialog").hidden) closeLetterSheet(); });
const STEPS = [["Drafted", "st_started"], ["Submitted", "st_sent"], ["Waiting", "st_wait"], ["Escalated", "st_esc"], ["Resolved", "st_done"]];
function progress(c) {
  const at = STEPS.findIndex(x => x[0] === c.status);
  return el("ol", { class: "steps", "aria-label": STATUS[c.status][lang === "ml" ? 0 : 1] }, STEPS.map(([st, key], i) =>
    el("li", { class: "step" + (i < at ? " done" : i === at ? " now" : "") + (st === "Escalated" ? " esc" : "") },
      st === "Escalated" && c.level >= 1 ? stepName(c.level) : t(key))));
}
function renderCases() {
  const list = $("#caseList"); if (!list) return; list.replaceChildren();
  const cs = snap.cases || [];
  const open = cs.filter(c => c.status !== "Resolved").length;
  $("#caseBadge").hidden = !open; $("#caseBadge").textContent = open;
  if (!cs.length) list.append(el("div", { class: "empty card" }, ic("doc", 44), t("no_cases")));
  const needs = (c) => c.status !== "Resolved" && (c.next?.needs_you || (c.actions || []).some(a => a.key === "review")) ? 1 : 0;
  cs.forEach(c => {                       // a case waiting for the person gets an outline (the order stays as it was)
    // The buttons come from the server, so their wording fits the situation (pension received / document submitted / mustering done ...).
    const acts = (c.actions || []).map(a => {
      const label = lang === "ml" ? a.ml : a.en;
      const go = async () => {
        if (a.confirm && !(await ask({ icon: "help", title: t("sure_h"), body: label + "?", ok: t("ok"), cancel: t("cancel_btn") }))) return;
        showTab("talk"); turn(a.do, { label });
      };
      const icon = ({ review: "doc", write: "doc", discard: "warn", appeal: "scale", followup: "send", replied: "chat", done: "check", next_steps: "compass" })[a.key] || (a.key.startsWith("done_") ? "check" : "");
      // "Document submitted" next to a "Submitted" badge reads like a status: say it as the action it is
      const shown = a.key.startsWith("done_") ? (lang === "ml" ? "ഇത് രേഖപ്പെടുത്തൂ: " : "Mark as done: ") + label : label;
      return el("button", { class: "btn" + (a.primary || a.key === "review" ? " primary" : ""), onclick: go }, icon ? ic(icon, 22) : "", shown);
    });
    list.append(el("div", { class: "card case" + (needs(c) ? " needs-you" : "") },
      el("div", { class: "case-head" }, el("b", {}, lang === "ml" ? c.title_ml : c.title_en),
        el("span", { class: "status st-" + c.status }, ic(ICON[c.status], 18), STATUS[c.status][lang === "ml" ? 0 : 1])),
      progress(c),
      c.next ? el("div", { class: "next" + (c.next.needs_you ? " needs" : "") }, ic(c.next.needs_you ? "bell" : "arrow", 20), el("span", {}, lang === "ml" ? c.next.ml : c.next.en)) : "",
      c.reference ? el("div", { class: "refline" }, isInternalRef(c.reference) ? el("span", { class: "tag" }, t("sim")) : "", refLabel(c.reference) + ": " + c.reference) : "",   // a real portal number is not "simulated"
      el("ul", { class: "timeline" }, c.events.map(e => el("li", {}, `${shortDate(e.date)}: ${lang === "ml" ? e.note_ml : e.note_en}`))),
      el("div", { class: "case-acts" }, acts, c.filing ? el("button", { class: "btn", onclick: () => openFiling(c.id) }, ic("send", 22), t("filing_btn")) : ""),
      (c.letters || []).length ? el("details", { class: "case-letters" }, el("summary", {}, ic("mail", 20), `${t("letters_h")} (${c.letters.length})`),
        ...c.letters.slice().reverse().map(l => letterRow(l))) : "",
      (c.actions || []).some(a => a.key === "appeal") ? el("div", { class: "note" }, t("appeal_hint")) : ""));
  });
  /* The demo clock can be moved ahead (Settings > Demo tools). While it is, say so on every screen, because dates the app works out ("7 December" with no year,
     "3 days left") are measured from THAT date, not from the real one. */
  const ahead = snap.day || 0, bar = $("#clockBar");
  if (bar) {                              // also shown for the whole of a demo, with a one-tap "Start over"
    const clock = ahead && snap.today;
    bar.hidden = !clock && !demoMode();
    $("#clockText").textContent = clock ? (lang === "ml"
      ? `ഡെമോ ക്ലോക്ക് ${ahead} ദിവസം മുന്നിലാണ്: ആപ്പിലെ ഇന്നത്തെ തീയതി ${shortDate(snap.today)}.`
      : `Demo clock is ${ahead} day${ahead === 1 ? "" : "s"} ahead: today in the app is ${shortDate(snap.today)}.`) : t("demo_bar");
  }
  const ll = $("#allLetters"); ll.replaceChildren();
  const all = cs.flatMap(c => (c.letters || []).map(l => ({ l, title: lang === "ml" ? c.title_ml : c.title_en })));
  all.sort((a, b) => (b.l.date?.iso || "").localeCompare(a.l.date?.iso || "") || b.l.id - a.l.id);
  if (!all.length) ll.append(el("p", { class: "note" }, t("no_letters")));
  all.forEach(x => ll.append(el("div", { class: "card" }, letterRow(x.l, x.title))));
  const rl = $("#remList"); rl.replaceChildren();
  const rems = snap.reminders || [];
  if (!rems.length) rl.append(el("p", { class: "note" }, t("no_rem")));
  rems.forEach(r => rl.append(el("div", { class: "card rem" }, el("span", { class: "pen" }, ic(r.fired ? "check" : "bell", 22)),
    el("div", {}, el("b", {}, shortDate(r.date)), lang === "ml" ? r.text_ml : r.text_en))));
  if (snap.today) $("#simDate").textContent = shortDate(snap.today) + ` (+${snap.day})`;
  document.querySelectorAll("input[name=mode]").forEach(r => r.checked = r.value === (snap.mode || "direct"));
}
document.querySelectorAll("input[name=mode]").forEach(r => r.onchange = async () => { if (r.checked) { await api("/api/settings", { session_id: sid, submit_mode: r.value }); snap.mode = r.value; } });
async function fastForward(days) {
  const r = await api("/api/fastforward", { session_id: sid, days }); takeResponse(r); $("#settings").hidden = true;
  toast(r.summary ? L(r.summary) : (lang === "ml" ? "+" + days + " ദിവസം" : "+" + days + " days") + " · " + shortDate(snap.today), 9000);
  if (r.view) { showTab("talk"); addApp(view); render(); speakView(view); }
  else if (view) { view = { ...view, day: snap.day }; }
}
document.querySelectorAll("[data-ff]").forEach(b => b.onclick = () => fastForward(+b.dataset.ff));
$("#deleteBtn").onclick = () => { $("#settings").hidden = true; showTab("talk"); turn({ action: "delete_request" }, { label: t("delete") }); };

/* ------------------------------------------------------------ simulated WhatsApp family view */
/* Real family updates on Telegram (shown only when the server has a bot token and family updates are on) */
const tgCount = (n) => lang === "ml" ? `${n} കുടുംബാംഗത്തെ ബന്ധിപ്പിച്ചിട്ടുണ്ട്` : `${n} family member${n > 1 ? "s" : ""} linked`;
let tgWatch = null;
function renderTelegram() {
  const tg = snap.telegram || {}, card = $("#tgCard"); if (!card) return;
  card.hidden = !tg.on || !snap.family;
  $("#tgStatus").textContent = tg.linked ? tgCount(tg.linked) : t("tg_none");
  $("#tgStop").hidden = !tg.linked;
}
function drawQr(rows) {             // the server sends the QR as rows of 0/1; drawn here as an SVG (no HTML from the server)
  const NS = "http://www.w3.org/2000/svg", n = rows.length, q = 4, svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${n + 2 * q} ${n + 2 * q}`); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "QR code");
  svg.setAttribute("shape-rendering", "crispEdges");
  let d = "";
  rows.forEach((r, y) => { for (let x = 0; x < n; x++) if (r[x] === "1") { let w = 1; while (r[x + w] === "1") w++; d += `M${x + q} ${y + q}h${w}v1h-${w}z`; x += w - 1; } });
  const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("fill", "#000"); svg.append(p);
  return svg;
}
$("#tgLinkBtn").onclick = async () => {
  let r; try { r = await api("/api/telegram/link", { session_id: sid }); } catch { return toast(t("tg_fail"), 6000); }
  $("#tgQr").replaceChildren(drawQr(r.qr)); $("#tgOpen").href = r.url; $("#tgLink").hidden = false;
  const before = snap.telegram?.linked || 0, until = Date.now() + r.minutes * 60000;
  clearInterval(tgWatch);
  tgWatch = setInterval(async () => {          // watch for the family member pressing Start, then hide the code
    if (Date.now() > until || $("#tab-family").hidden) { clearInterval(tgWatch); $("#tgLink").hidden = true; return; }
    try {
      const s = await api("/api/telegram/status", { session_id: sid });
      if (s.linked > before) { clearInterval(tgWatch); $("#tgLink").hidden = true; snap.telegram = s; renderTelegram(); toast(t("tg_linked")); }
    } catch {}
  }, 3000);
};
$("#tgStop").onclick = async () => {
  if (!await ask({ icon: "warn", title: t("tg_stop") + "?", body: t("tg_stop_q"), ok: t("tg_stop"), cancel: t("cancel_btn") })) return;
  try { takeResponse(await api("/api/telegram/unlink", { session_id: sid })); toast(t("tg_stopped")); } catch { toast(t("tg_fail"), 6000); }
};

/* A flag sent from Telegram reaches the server, not this page. While someone is linked and the page is in view, look for news every
   15 seconds: refresh the cases and the family feed, light the bell, and say what came. Never changes what is on screen. */
setInterval(async () => {
  if (!token || !sid || document.hidden || !snap.telegram?.linked) return;
  let r; try { r = await api("/api/session/" + encodeURIComponent(sid), null, "GET"); } catch { return; }
  const sig = (x) => JSON.stringify([(x.feed || []).map(f => [f.id, f.letter?.status]), (x.cases || []).map(c => [c.id, c.status]), x.telegram]);
  if (sig(r) === sig(snap) && r.view?.pending === view?.pending) return;       // nothing new: leave the screen alone
  const seen = new Set((snap.feed || []).map(f => f.id)), fresh = (r.feed || []).filter(f => !seen.has(f.id) && f.kind === "flag");
  const { view: v, ...rest } = r; snap = rest;
  if (view && v) { view.pending = v.pending; renderPending(); }
  renderCases(); renderFamily();
  fresh.forEach(f => {                       // said in the chat as well, like any other news, and read aloud if reading is on
    const note = (f.letter?.flag_note || "").trim(), idle = view?.stage === "idle";
    const m = { role: "app", news: true,
      ml: "⚠ കുടുംബം കത്തിൽ ഒരു തെറ്റ് ചൂണ്ടിക്കാട്ടി" + (note ? `: “${note}”.` : ".") + (idle ? " കാണാൻ താഴെ 'കേൾക്കൂ' തൊടൂ." : " കത്ത് മാറ്റാം, അല്ലെങ്കിൽ അങ്ങനെ തന്നെ അയയ്ക്കാം; തീരുമാനം നിങ്ങളുടേതാണ്."),
      en: "⚠ Your family flagged a mistake in the letter" + (note ? `: “${note}”.` : ".") + (idle ? " Tap 'Hear it' below to see it." : " You can change the letter, or send it as it is; it is your decision.") };
    chatLog.push(m); saveLog(); renderChat(); speak(spoken(m));
    toast(m[lang === "ml" ? "ml" : "en"], 9000);
  });
}, 15000);

function renderFamily() {
  renderTelegram();
  const feed = $("#waFeed"); if (!feed) return; feed.replaceChildren();
  $("#waTitle").textContent = $("#famTitle").textContent = (lang === "ml" ? "കുടുംബം · " : "Family · ") + (view?.first_name || "");
  const off = !snap.family;                                        // family updates off: no simulated WhatsApp, an explanation and a switch instead
  $("#tab-family").classList.toggle("fam-is-off", off); $("#famOff").hidden = !off;
  if (off) return;
  let lastDay = null;
  (snap.feed || []).forEach(f => {
    const day = shortDate(f.date);
    if (day !== lastDay) { feed.append(el("div", { class: "wa-day" }, day)); lastDay = day; }
    const b = el("div", { class: "bub" + (f.kind === "family_ack" ? " sys" : "") }, lang === "ml" ? f.text_ml : f.text_en);
    const open = f.kind === "draft" && f.letter;
    if (open) {                       // the letter arrives as an attachment card; tapping it opens the text
      const prev = el("details", { class: "preview" }, el("summary", {}, ""), ...letterBlocks(f.letter, "feedLetter" + f.letter_id));
      b.append(el("button", { class: "attach", type: "button", onclick: () => { prev.open = !prev.open; } },
        el("span", { class: "doc", "aria-hidden": "true" }, "PDF"), el("span", {}, el("b", {}, t("wa_letter")), el("small", {}, t("wa_tap")))), prev);
    }
    b.append(el("div", { class: "t" }, shortDate(f.date) + " ", el("span", { class: "tick2", "aria-hidden": "true" }, "✓✓")));
    feed.append(b);
    if (open && f.letter.status === "sent") feed.append(el("div", { class: "wa-day" }, "✔ " + STATUS.Submitted[lang === "ml" ? 0 : 1]));
    else if (open && f.letter.status !== "cancelled") feed.append(el("div", { class: "qr" },
      el("button", { type: "button", onclick: async () => takeResponse(await api("/api/family/seen", { session_id: sid, letter_id: f.letter_id })) }, t("seen")),
      el("button", { type: "button", class: "warn", onclick: () => flagMistake(f.letter_id) }, t("flag"))));
  });
  requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
}
async function flagMistake(letterId) {
  const note = await ask({ icon: "warn", title: t("flag_h"), body: t("flag_ask"), input: t("flag_ask"), ok: t("flag_send"), cancel: t("cancel_btn") });
  if (note == null) return;
  const r = await api("/api/family/flag", { session_id: sid, letter_id: letterId, note }); takeResponse(r);
  if (r.view) { showTab("talk"); addApp(view); render(); speakView(view); } else toast("✔");
}

/* ------------------------------------------------------------ speech output (Sarvam, browser fallback) */
let playback = null, playing = false;
function stopPlayback() {
  readToken++;
  if (playback) { playback.cancelled = true; try { playback.audio?.pause(); } catch {} }
  try { speechSynthesis.cancel(); } catch {}
  playback = null; if (playing) { playing = false; setMicState(micState === "speaking" ? "idle" : micState); }
}
function browserVoices() {          // the voice list loads late in some browsers
  return new Promise(res => {
    const now = speechSynthesis.getVoices(); if (now.length) return res(now);
    const done = () => res(speechSynthesis.getVoices()); speechSynthesis.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 1200);
  });
}
/* Read a letter aloud line by line, lighting up the line being read. The next line is fetched while the current one plays, so there is
   no gap. "slow" stretches every voice. If the server has no voice, the plain text is read by the browser voice instead (no highlight). */
let readToken = 0;
async function ttsClips(text, slow) {
  try {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders() }, body: JSON.stringify({ text, voice: voiceGender, lang, slow: !!slow }) });
    return r.ok ? (await r.json()).clips : null;
  } catch { return null; }
}
function playClips(clips, job) {
  return (async () => { for (const c of clips) { if (job.cancelled) return; await new Promise((res, rej) => { const a = new Audio("data:audio/wav;base64," + c); job.audio = a; a.onended = res; a.onerror = rej; a.play().catch(rej); }); } })();
}
async function readLetter(v, { force = false, slow = false } = {}) {
  const L = v?.ui?.letter, plan = L?.read; if (!plan) return speak(spoken(v.reply), { force });
  if (!narrationOn && !force) return;
  const blk = lang === "en" && plan.en.lines.length ? "en" : "ml", P = lang === "en" ? plan.en : plan.ml;
  const els = [...document.querySelectorAll(`#letterBox [data-blk="${blk}"] .ln`)];
  const items = [];
  if (P.intro) items.push({ text: P.intro });
  P.lines.forEach((x, i) => { if (x && x.trim()) items.push({ text: x, el: lang === "en" && plan.en.lines.length ? els[i] : (blk === "ml" ? els[i] : null) }); });
  if (P.outro) items.push({ text: P.outro });
  stopPlayback(); const my = ++readToken;
  const job = { cancelled: false }; playback = job; playing = true; if (micState === "idle") setMicState("speaking");
  const finish = () => { if (playback === job) { playing = false; playback = null; if (micState === "speaking") setMicState("idle"); } els.forEach(e => e.classList.remove("reading")); };
  let next = ttsClips(items[0].text, slow);
  for (let i = 0; i < items.length; i++) {
    if (job.cancelled || my !== readToken) return finish();
    const clips = await next;
    next = i + 1 < items.length ? ttsClips(items[i + 1].text, slow) : null;
    if (!clips) { finish(); return speak(items.slice(i).map(x => x.text).join(". "), { force: true }); }        // no server voice: browser voice reads the rest
    els.forEach(e => e.classList.remove("reading"));
    if (items[i].el) { items[i].el.classList.add("reading"); items[i].el.scrollIntoView({ block: "center", behavior: "smooth" }); }
    try { await playClips(clips, job); } catch { break; }
  }
  finish();
}
/* What the chatbot says after its question: the choices on the screen, so a person who cannot read them can still pick. */
function optionsSpoken(v) {
  const u = v?.ui || {}; let items = [], more = false;
  if (u.kind === "ask") {
    if (u.choices) items = u.choices.map(L);
    else if (u.options) { items = u.options.items.map(L); more = !!u.options.more; }
    (u.buttons || []).forEach(b => items.push(L(b)));
  } else if (u.kind === "cards") items = u.cards.map(L);
  else if (u.kind === "buttons") items = (u.buttons || []).map(L);
  else if (u.kind === "yesno" && (u.yes || u.no)) items = [u.yes ? L(u.yes) : t("yes"), u.no ? L(u.no) : t("no")];
  else if (v.stage === "idle" && u.kind === "idle" && !u.checklist) items = SITUATIONS.map(x => lang === "ml" ? x[2] : x[3]);
  if (!items.length) return "";
  return " " + t("options_are") + " " + items.join(". ") + "." + (more ? " " + t("or_more") : "");
}
const withOptions = (text, v) => text + optionsSpoken(v);
/* One place that speaks a view: a letter is read line by line with highlighting, anything else as one piece. */
const speakView = (v, o) => (v?.ui?.kind === "letter" && v.ui.letter?.read && !v.short) ? readLetter(v, o) : speak(withOptions(spoken(v.reply), v), o);
/* Clips for short lines are kept for this visit, so a line heard before (the welcome, "Voice on", a screen name) plays at once the next time. */
const ttsCache = new Map();
async function ttsFetch(text) {
  const k = `${voiceGender}|${lang}|${text}`;
  if (ttsCache.has(k)) return { clips: ttsCache.get(k) };
  const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders() }, body: JSON.stringify({ text, voice: voiceGender, lang }) });
  if (!r.ok) { let sp = ""; try { sp = (await r.json()).speakable || ""; } catch {} return { error: true, speakable: sp }; }
  const { clips } = await r.json();
  if (text.length <= 400) { if (ttsCache.size >= 30) ttsCache.delete(ttsCache.keys().next().value); ttsCache.set(k, clips); }
  return { clips };
}
/* A reply cut for speaking: the first sentence alone (a very short one takes the next with it), then the rest in pieces of about 120
   characters at sentence ends. */
function speechPieces(text) {
  const sents = text.split(/(?<=[.?!।:])\s+/).map(x => x.trim()).filter(Boolean);
  if (sents.length < 2) return [text];
  let first = sents.shift(); while (first.length < 20 && sents.length) first += " " + sents.shift();
  const out = [first]; let cur = "";
  for (const x of sents) { if (cur && cur.length + x.length > 120) { out.push(cur); cur = x; } else cur = cur ? cur + " " + x : x; }
  if (cur) out.push(cur);
  return out;
}
async function speak(text, { force = false } = {}) {
  if (!narrationOn && !force) return;
  stopPlayback();
  const job = { cancelled: false }; playback = job; playing = true; if (micState === "idle") setMicState("speaking");
  const done = () => { if (playback === job) { playing = false; playback = null; if (micState === "speaking") setMicState("idle"); } job.onend && job.onend(); };
  const clean = text.replace(/\n+/g, ". ");
  let forBrowser = clean;                       // if the server has no voice, it returns the text with English words in Malayalam script
  /* The first sentence is voiced and played on its own, so the voice starts about a second after the reply instead of waiting for the
     whole reply (4-5 s with its options); the other pieces are voiced while it plays. */
  const parts = speechPieces(clean);
  const get = (x) => ttsFetch(x).catch(() => ({ error: true }));
  const got = [get(parts[0])];
  try {
    for (let i = 0; i < parts.length; i++) {
      const r = await got[i];
      if (job.cancelled) return;
      if (i === 0) for (let j = 1; j < parts.length; j++) got[j] = get(parts[j]);
      if (r.error) {                                   // no server voice: the browser reads what is left (the server spells it for that voice)
        const rest = parts.slice(i).join(" "), w = i === 0 && parts.length === 1 ? r : await get(rest);
        if (!w.error && w.clips) { r.clips = w.clips; } else { forBrowser = (w.speakable || rest); throw new Error("tts"); }
      }
      $("#audioNote").textContent = "";
      for (const c of r.clips) {
        if (job.cancelled) return;
        await new Promise((res, rej) => { const a = new Audio("data:audio/wav;base64," + c); job.audio = a; a.onended = res; a.onerror = rej; a.play().catch(rej); });
      }
      if (r.error) break;                             // the rest was voiced in one piece just above
    }
    return done();
  } catch {
    if (job.cancelled) return;
  }
  // fallback: browser voice (slow); if no Malayalam voice exists the text on screen is the answer
  try {
    const voices = await browserVoices();
    if (lang === "en" && !/[\u0d00-\u0d7f]/.test(forBrowser)) {            // English text: any English browser voice will do
      const en = voices.filter(x => /^en/i.test(x.lang)); const ev = en.find(x => /en[-_]IN/i.test(x.lang)) || en.find(x => /natural|online|neural|google/i.test(x.name)) || en[0];
      if (!ev) { $("#audioNote").textContent = "🔇 " + t("no_audio"); return done(); }
      const eu = new SpeechSynthesisUtterance(forBrowser); eu.lang = ev.lang; eu.voice = ev; eu.rate = 0.85;
      await new Promise(res => { eu.onend = eu.onerror = () => { done(); res(); }; speechSynthesis.speak(eu); });
      return;
    }
    const ml = voices.filter(x => /^ml/i.test(x.lang));
    const v = ml.find(x => /natural|online|neural|google/i.test(x.name)) || ml[0];     // prefer the better-sounding voices
    if (!v) { $("#audioNote").textContent = "🔇 " + t("no_audio"); return done(); }
    const u = new SpeechSynthesisUtterance(forBrowser); u.lang = "ml-IN"; u.voice = v; u.rate = 0.8;
    await new Promise(res => { u.onend = u.onerror = () => { done(); res(); }; speechSynthesis.speak(u); });
  } catch { $("#audioNote").textContent = "🔇 " + t("no_audio"); done(); }
}

/* ------------------------------------------------------------ microphone: tap start/stop, silence rules */
let micWhy = "", engines = null, micState = "idle", rec = null, sr = null, level = 0, lastVoice = 0, peak = 0, noise = 0, askedAt = 0, calib = [], timer = null, phase = "idle";
const SILENCE_MS = 6000, GRACE_MS = 4000;
function setMicState(s) {
  micState = s;
  const svb = $("#setVoiceBtn");
  if (svb) {
    svb.classList.toggle("listening", svMode && s === "listening");
    const card = $("#setVoice"); card.hidden = !(svMode && (s === "listening" || s === "thinking"));
    if (!card.hidden) card.style.top = Math.round((document.querySelector("header.top")?.getBoundingClientRect().bottom || 72) + 8) + "px";
  }
  if (svMode) { $("#svState").textContent = s === "listening" ? t("sv_listen") : t("thinking"); }
  const b = $("#micBtn"); if (!b) return;
  if (svMode) s = "idle";                                   // the settings microphone is listening, not the conversation's: keep this one still
  b.classList.toggle("listening", s === "listening"); b.classList.toggle("speaking", s === "speaking");
  $("#micIcon").replaceChildren(ic(s === "listening" ? "stop" : s === "speaking" ? "stop" : "mic", 32));      // a tap while it talks stops it: the same square as "stop listening"
  $("#micState").textContent = { idle: t("tap_to_speak"), listening: t("listening"), speaking: t("speaking"), thinking: t("thinking") }[s] || "";
  b.setAttribute("aria-label", $("#micState").textContent);
  const lm = $("#loginMic");
  if (lm) { lm.classList.toggle("listening", s === "listening"); $("#loginMicIcon").replaceChildren(ic(s === "listening" ? "stop" : "mic", 28)); $("#loginMicText").textContent = $("#micState").textContent; }
}
const loginOpen = () => !$("#login").hidden;
const typeInstead = () => { if (loginOpen()) (step === "code" ? cbox : pbox).focus({ preventScroll: true }); else openType(); };
$("#loginMic").onclick = $("#micBtn").onclick = async () => {
  if (playing) { stopPlayback(); return; }        // a tap during a reply stops playback
  if (micState === "listening") return finishListening("tap");
  if (busy) return;
  startListening();
};
async function startListening() {
  $("#heard").textContent = ""; stopPlayback();
  peak = 0; noise = 0; calib = []; lastVoice = Date.now(); phase = "listening"; askedAt = 0;
  try {
    const eng = engines || (engines = await api("/api/health", null, "GET").catch(() => ({})));
    if (eng.sarvam) {            // preferred: Sarvam speech-to-text (record, then transcribe on stop)
      rec = await SarvamSTT.start({ onLevel, onPartial: loginOpen() ? loginLive : svMode ? svLive : null, sessionId: sid, token, lang, login: loginOpen() }); sr = null;
    } else if (eng.wispr && !loginOpen()) {      // optional (needs a login, so not on the sign-in screen): Wispr Flow streaming
      const tok = await api("/api/wispr/token", { session_id: sid });
      if (!tok.configured || !tok.access_token) throw new Error("wispr");

      rec = await WisprFlow.start({ token: tok.access_token, wsUrl: tok.ws_url, firstName: view?.first_name || "",
        onLevel: onLevel, onError: () => { rec && (rec.failed = true); } });
      sr = null;
    } else if (!startWebSpeech()) { toast(t(window.SpeechRecognition || window.webkitSpeechRecognition ? "type_now" : "mic_nosupport"), 9000); typeInstead(); return; }
  } catch (e) {
    if (e && (e.name === "NotAllowedError" || e.name === "NotFoundError")) { toast(t(e.name === "NotAllowedError" ? "mic_blocked" : "mic_missing"), 9000); typeInstead(); return; }
    if (!startWebSpeech()) { toast(t("type_now")); typeInstead(); return; }
  }
  setMicState("listening");
  clearInterval(timer); timer = setInterval(silenceTick, 200);
}
function onLevel(rms) {
  level = rms; peak = Math.max(peak, rms);
  const now = Date.now();
  if (calib.length < 3) { calib.push(rms); noise = Math.min(...calib); }
  const thr = Math.max(0.012, noise * 2.5);
  if (rms > thr) { lastVoice = now; if (phase === "asked") { phase = "listening"; askedAt = 0; } }
}
function silenceTick() {
  if (micState !== "listening") return clearInterval(timer);
  const now = Date.now();
  if (phase === "listening" && now - lastVoice > SILENCE_MS) {            // 6 s of silence: ask
    phase = "asked"; askedAt = Infinity;                                  // grace starts when the question finishes
    const q = $("#heard"); q.textContent = "… " + t("still");
    const job = speak(spoken({ ml: "ഇപ്പോഴും സംസാരിക്കുന്നുണ്ടോ?", en: "Are you still there?" }));
    Promise.resolve(job).then(() => { if (phase === "asked") askedAt = Date.now(); });
    if (!playing) askedAt = Date.now();
  } else if (phase === "asked" && askedAt !== Infinity && now - askedAt > GRACE_MS) {   // 4 s more: stop
    finishListening("silence");
  }
}
function startWebSpeech() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return false;
  sr = new SR(); sr.lang = lang === "en" ? "en-IN" : "ml-IN"; sr.interimResults = true; sr.continuous = true;
  sr.text = ""; sr.onresult = (e) => { let s = ""; for (const r of e.results) s += r[0].transcript + " "; sr.text = s.trim(); if (loginOpen()) loginLive(sr.text); else if (svMode) svLive(sr.text); lastVoice = Date.now(); peak = Math.max(peak, 0.05); if (phase === "asked") { phase = "listening"; askedAt = 0; } $("#heard").textContent = t("heard") + ": " + sr.text; };
  sr.onerror = (e) => { if (["not-allowed", "service-not-allowed", "network", "audio-capture"].includes(e.error)) { sr.failed = e.error; micWhy = e.error; if (micState === "listening") finishListening("error"); } };
  sr.onend = () => { if (micState === "listening" && !sr.stopping) { try { sr.start(); } catch {} } };
  try { sr.start(); return true; } catch { return false; }
}
async function finishListening(why) {
  clearInterval(timer); if (micState !== "listening") return;
  stopPlayback(); setMicState("thinking"); let text = "";
  try {
    if (rec) { const r = rec; rec = null; text = await r.stop(); if (r.failed && !text) { why = "error"; micWhy = "retry"; engines = null; } }   // the server's speech service failed: ask again, and the next tap uses the browser's recognition
    else if (sr) { sr.stopping = true; const s = sr; sr = null; try { s.stop(); } catch {} await new Promise(r => setTimeout(r, 400)); text = s.text || ""; if (s.failed) why = "error"; }
  } catch { why = "error"; }
  phase = "idle"; setMicState("idle");
  $("#heard").textContent = text ? t("heard") + ": " + text : "";
  if (loginOpen()) return loginHeard(text, why);
  if (svMode) return svHeard(text);
  if (why === "error" && !text) {
    const k = /not-allowed|service-not-allowed/.test(micWhy) ? "mic_blocked" : micWhy === "network" ? "mic_network" : micWhy === "audio-capture" ? "mic_missing" : micWhy === "retry" ? "mic_retry" : "type_now";
    micWhy = ""; toast(t(k), 9000); openType(); return turn({ action: "no_speech", reason: "error" });
  }
  if (!text.trim()) return turn({ action: "no_speech", reason: peak < 0.02 ? "quiet" : "empty" });
  turn({ text });
}

/* ------------------------------------------------------------ help: phrases the app answers itself, the Help sheet, "Need help?", Talk to someone */
/* static/help.json lists the safe things anyone may need at any moment (sound, text size, language, letters, cases, family, hear it again,
   a person, settings, help). A typed or spoken sentence is checked against it first; a match is done here and never reaches the server.
   Each pattern must match the whole sentence after helpNorm(), the same steps tests/test_help.py runs, so a sentence about a pension never matches. */
let HELP = null, needHelp = 0, lastFails = 0, idleT = null;
fetch("/static/help.json").then(r => r.json()).then(j => {
  HELP = j.intents.map(i => ({ ...i, re: i.patterns.map(p => new RegExp("^(?:" + mlFold(p.normalize("NFC")) + ")$")) }));
}).catch(() => {});
/* Speech engines write the same word differently: short or long u / i at the end (വലുതാക്കു / വലുതാക്കൂ), and old-style chillu letters
   with a joiner. Both the heard text and the patterns are folded the same way, so either spelling matches. */
const mlFold = (s) => s.replace(/[\u200c\u200d]/g, "").replace(/\u0d42/g, "\u0d41").replace(/\u0d40/g, "\u0d3f");
function helpNorm(s) {
  s = mlFold(s.normalize("NFC")).toLowerCase().replace(/’/g, "'").replace(/'/g, "");
  s = s.replace(/[.,!?;:"।()\-]+/g, " ").replace(/[\t\n]/g, " ").replace(/ +/g, " ").trim();
  return s.replace(/^(please|pls) /, "").replace(/ (please|pls)$/, "");
}
function helpIntent(text) {
  if (!HELP || !text || text.length > 80) return null;
  const n = helpNorm(text);
  return HELP.find(i => i.re.some(r => r.test(n))) || null;
}
const tabClick = (name) => document.querySelector(`.tabs button[data-tab="${name}"]`).click();
const HELP_DO = {
  sound_off: () => narrationOn ? toggleVoice() : toast(t("voice_off")),
  sound_on: () => narrationOn ? speak(t("voice_on"), { force: true }) : toggleVoice(),
  bigger: () => $("#sizeUp").click(), smaller: () => $("#sizeDown").click(),
  english: () => setLang("en"), malayalam: () => setLang("ml"),
  letters: () => { showTab("cases"); narrate(both("letters_h")); setTimeout(() => $("#allLetters").scrollIntoView({ block: "center", behavior: "smooth" }), 60); },
  cases: () => tabClick("cases"), family: () => tabClick("family"),
  repeat: () => { showTab("talk"); replayLatest(); },
  person: () => openPerson(), settings: () => $("#profileBtn").click(), help: () => openHelp(),
  // the look, the voice and the screen: everything in Settings can also be said
  dark: () => setTheme("dark"), light: () => setTheme("light"),
  motion_off: () => setMotion("off"), motion_on: () => setMotion("on"),
  slow: () => { showTab("talk"); view?.ui?.kind === "letter" && view.ui.letter?.read ? readLetter(view, { force: true, slow: true }) : replayLatest(); },
  stop: () => stopPlayback(),
  voice_male: () => $('[data-voice="male"]').click(), voice_female: () => $('[data-voice="female"]').click(),
  screen_help_on: () => { if (!screenHelp()) $("#screenHelpBtn").click(); else toast(t("screen_help_on")); },
  screen_help_off: () => { if (screenHelp()) $("#screenHelpBtn").click(); else toast(t("screen_help_off")); },
  talk: () => tabClick("talk"), portal: () => tabClick("portal"), install: () => installApp(),
  close: () => { closeDisplay(); closeHelp(); closePerson(); if (!$("#settings").hidden) $("#settingsClose").click(); },
};
function setTheme(x) { themeChoice = x; store.set("theme", x); applyTheme(); applyStatic(); toast(t(x === "dark" ? "theme_dark" : "theme_light")); }
function setMotion(x) { motionChoice = x; store.set("motion", x); applyMotion(); toast(t("dm_motion") + ": " + t(x === "on" ? "on_lbl" : "off_lbl")); }
function runHelp(intent) {
  $("#heard").textContent = ""; $("#typeInput").value = "";
  closeHelp(); needHelp = 0; renderNeedHelp();
  (HELP_DO[intent.id] || openHelp)();
}
const helpById = (id) => (HELP || []).find(i => i.id === id);
/* What the person can say to the question on the screen right now: a few answers that work, each also a button. */
function sayNow() {
  const v = view || {}, u = v.ui || {}, st = v.stage, ex = [];
  const ans = (ml, en, value) => ex.push({ ml, en, go: { action: "answer", value } });
  if (u.kind === "letter") { ans("ശരി, അയയ്ക്കൂ", "Yes, send it", "yes"); ans("മാറ്റണം", "Change it", "change"); ans("വേണ്ട", "No, don't send", "no"); }
  else if (u.kind === "yesno" || u.kind === "confirm") { ans(u.yes?.ml || "ശരി", u.yes?.en || "Yes", "yes"); ans(u.no?.ml || "അല്ല", u.no?.en || "No", "no"); }
  else if (u.kind === "ask" && u.choices) u.choices.slice(0, 4).forEach(c => ex.push({ ml: c.ml, en: c.en, go: { action: "pick", value: c.value } }));
  else if (u.kind === "ask" && u.options) u.options.items.slice(0, 4).forEach(c => ex.push({ ml: c.ml, en: c.en, go: { action: "pick", value: c.value } }));
  else if (u.kind === "cards") u.cards.slice(0, 4).forEach(c => ex.push({ ml: c.ml, en: c.en, go: { action: "pick", value: c.value } }));
  else if (st === "idle" || !st) SITUATIONS.slice(0, 4).forEach(([value, , ml, en]) => ex.push({ ml, en, go: { action: "pick", value } }));
  if (u.kind === "ask" && (u.dontknow || u.optional)) ex.push({ ml: "അറിയില്ല", en: "I don't know", go: { text: "അറിയില്ല" } });
  return ex;
}
function sayButtons(n = 4) {
  return el("div", { class: "say-now" }, sayNow().slice(0, n).map(x => el("button", { class: "chipbtn", type: "button",
    onclick: () => { closeHelp(); showTab("talk"); turn(x.go, { label: lang === "ml" ? x.ml : x.en }); } }, "“" + (lang === "ml" ? x.ml : x.en) + "”")));
}
const lastQuestion = () => { const m = [...chatLog].reverse().find(x => x.role !== "user"); return m ? (lang === "ml" ? m.ml : m.en) : ""; };
function openHelp() {
  closeDisplay();
  const glyph = (txt) => el("span", { class: "ico glyph lat", "aria-hidden": "true" }, txt);
  const items = [
    // what she most likely needs first: hear it again, or a real person; then the screen and the language; then the other pages
    ["repeat", ic("play", 26)], ["person", ic("phone", 26)],
    [narrationOn ? "sound_off" : "sound_on", ic(narrationOn ? "mute" : "speaker", 26)], ["bigger", glyph("A+")], ["smaller", glyph("A−")],
    [lang === "ml" ? "english" : "malayalam", glyph(lang === "ml" ? "EN" : "മല")],
    [document.documentElement.dataset.theme === "dark" || (themeChoice === "auto" && matchMedia("(prefers-color-scheme: dark)").matches) ? "light" : "dark", ic("sun", 26)],
    ["slow", ic("clock", 26)],
    ["letters", ic("mail", 26)], ["cases", ic("doc", 26)], ["family", ic("chat", 26)], ["settings", ic("sliders", 26)]];
  $("#helpActions").replaceChildren(...items.map(([id, icon]) => {
    const it = helpById(id); if (!it) return "";
    return el("button", { class: "help-act" + (id === "person" ? " strong" : ""), type: "button", onclick: () => runHelp(it) },
      icon, el("b", {}, L(it)), el("small", {}, t("say_lbl") + ": “" + it.say[lang === "ml" ? 0 : 1] + "”"));
  }));
  const q = lastQuestion(), ex = sayNow();
  $("#helpSay").replaceChildren(...(q || ex.length ? [
    el("h3", {}, t("you_can_say")),
    q ? el("div", { class: "help-q" }, el("small", {}, t("the_question")), el("span", {}, q),
      el("button", { class: "say-chip", type: "button", onclick: () => replayLatest() }, ic("play", 18), el("span", {}, t("listen")))) : "",
    ex.length ? sayButtons() : ""] : []));
  $("#helpSheet").hidden = false;
  narrate({ short: both("help_h"), ml: "ഇത് സഹായം. വേണ്ടതിൽ തൊടൂ, അല്ലെങ്കിൽ അത് പറയൂ. ആരോടെങ്കിലും സംസാരിക്കാനുള്ള വഴിയും ഇവിടെയുണ്ട്.",
    en: "This is help. Tap what you need, or say it. A way to talk to a person is here too." });
}
function closeHelp() { $("#helpSheet").hidden = true; }
/* "Need help?" under the conversation: after an answer the app could not use, after the microphone heard nothing (the server counts both),
   or after 30 seconds with no tap or key. After two in a row it also shows answers that work and "Talk to someone". */
function renderNeedHelp() {
  document.querySelectorAll("#ui .need-help").forEach(n => n.remove());
  if (!needHelp || !view || view.deleted) return;
  const chip = el("button", { class: "chipbtn need-chip", type: "button", onclick: openHelp }, ic("help", 20), t("need_help"));
  const card = needHelp < 2 ? el("div", { class: "need-help" }, chip) : el("div", { class: "need-help lvl2 card" },
    sayNow().length ? el("div", { class: "note" }, t("you_can_say")) : "", sayNow().length ? sayButtons(3) : "",
    el("div", { class: "row wrap" }, chip, el("button", { class: "chipbtn", type: "button", onclick: openPerson }, ic("phone", 20), t("person_h"))));
  $("#ui").append(card);
}
const anySheetOpen = () => ["#helpSheet", "#personSheet", "#filingSheet", "#conceptSheet", "#settings", "#letterSheet", "#dialog", "#login", "#splash", "#demoSheet", "#whoSheet", "#tour"].some(s => !$(s).hidden);
function armIdle() {
  clearTimeout(idleT);
  idleT = setTimeout(() => {
    if (!token || !view || anySheetOpen() || busy || playing || micState !== "idle" || document.body.dataset.tab !== "talk") return armIdle();
    if (!needHelp) { needHelp = 1; renderNeedHelp(); }
  }, 30000);
}
["pointerdown", "keydown"].forEach(e => addEventListener(e, armIdle, true));
$("#helpBtn").onclick = openHelp;
$("#helpClose").onclick = closeHelp;
$("#helpSheet").addEventListener("click", e => { if (e.target === $("#helpSheet")) closeHelp(); });
/* Talk to someone: the person's own panchayat / municipality office, an Akshaya centre, the Chief Minister's grievance line 1076, and a
   short summary of their case they can read out on the phone or show at the counter. No number here is made up; the app calls nobody. */
function caseSummary() {
  const ml = lang === "ml", lines = [], lb = view?.local_body ? L(view.local_body) : "";
  if (view?.first_name) lines.push((ml ? "പേര്: " : "Name: ") + view.first_name);
  if (lb) lines.push((ml ? "തദ്ദേശ സ്ഥാപനം: " : "Local body: ") + lb);
  const open = (snap.cases || []).filter(c => c.status !== "Resolved");
  open.forEach(c => {
    lines.push("", (ml ? c.title_ml : c.title_en) + " · " + STATUS[c.status][ml ? 0 : 1]);
    if (c.reference) lines.push(refLabel(c.reference) + ": " + c.reference);
    const e = (c.events || [])[c.events.length - 1];
    if (e) lines.push(shortDate(e.date) + ": " + (ml ? e.note_ml : e.note_en));
    if (c.next) lines.push((ml ? "അടുത്തത്: " : "Next: ") + (ml ? c.next.ml : c.next.en));
  });
  if (!open.length) lines.push("", ml ? "ഇതുവരെ ആവശ്യങ്ങളൊന്നും രേഖപ്പെടുത്തിയിട്ടില്ല." : "No cases recorded yet.");
  return lines.join("\n").trim();
}
/* Checked 7 Dec 2026: 1076 is on cmo.kerala.gov.in. Checked 9 Dec 2026 from India: the Akshaya portal's main page loads but its
   centres list does not, so the button searches Google Maps (nearest centres, phone numbers, hours, directions) and the portal is a second link. */
const CMO_URL = "https://cmo.kerala.gov.in/index-en.html";
const AKSHAYA_URL = "https://akshaya.kerala.gov.in/";
const akshayaMap = () => "https://www.google.com/maps/search/?api=1&query=" +
  encodeURIComponent(view?.district?.en ? `Akshaya centre ${view.district.en} Kerala` : "Akshaya centre near me");
function openPerson() {
  closeHelp(); closeDisplay();
  const ml = lang === "ml", lb = view?.local_body ? L(view.local_body) : "", dist = view?.district;
  const place = (icon, title, text, ...extra) => el("div", { class: "card person-card" }, el("div", { class: "person-head" }, ic(icon, 24), el("b", {}, title)), el("p", {}, text), ...extra);
  const summary = caseSummary();
  $("#personBody").replaceChildren(
    place("home", ml ? `${lb || "നിങ്ങളുടെ പഞ്ചായത്ത് / നഗരസഭ"} ഓഫീസ്` : `${lb || "Your panchayat or municipality"} office`,
      ml ? "ക്ഷേമ പെൻഷൻ വിഭാഗത്തിൽ ചോദിക്കൂ. പെൻഷൻ എന്തുകൊണ്ട് നിന്നു എന്ന് അവർക്ക് നോക്കാം, പരാതിയും അപ്പീലും സ്വീകരിക്കാം."
         : "Ask for the welfare pension section. They can look up why a pension stopped, and take a complaint or an appeal."),
    place("idcard", ml ? "അക്ഷയ കേന്ദ്രം" : "Akshaya centre",
      ml ? "മസ്റ്ററിംഗിനും ഓൺലൈൻ അപേക്ഷകൾക്കും അക്ഷയ കേന്ദ്രം സഹായിക്കും. അടുത്തുള്ള കേന്ദ്രങ്ങളും അവയുടെ ഫോൺ നമ്പറും സമയവും വഴിയും മാപ്പിൽ കാണാം. അടുത്തുള്ള കേന്ദ്രം പഞ്ചായത്ത് ഓഫീസിലും ചോദിക്കാം."
         : "An Akshaya centre helps with mustering and online forms. The map shows the nearest centres with their phone numbers, hours and directions. Your panchayat office can also tell you the nearest one.",
      el("div", { class: "row wrap" },
        el("a", { class: "btn", href: akshayaMap(), target: "_blank", rel: "noopener" }, ic("link", 20),
          dist ? (ml ? `${dist.ml} ജില്ലയിലെ അക്ഷയ കേന്ദ്രങ്ങൾ മാപ്പിൽ` : `Akshaya centres in ${dist.en} on the map`) : (ml ? "അടുത്തുള്ള അക്ഷയ കേന്ദ്രങ്ങൾ മാപ്പിൽ" : "Nearest Akshaya centres on the map")),
        el("a", { class: "btn", href: AKSHAYA_URL, target: "_blank", rel: "noopener" }, ic("link", 20), "akshaya.kerala.gov.in"))),
    place("phone", ml ? "1076 · കേരള മുഖ്യമന്ത്രിയുടെ പരാതി ഹെൽപ്പ്‌ലൈൻ (സൗജന്യം)" : "1076 · Kerala Chief Minister's grievance helpline (toll-free)",
      ml ? "പരാതി ആരും കേൾക്കുന്നില്ലെങ്കിൽ ഇവിടെ വിളിക്കാം. cmo.kerala.gov.in വഴി ഓൺലൈനായി പരാതി നൽകാം, അതിന്റെ സ്ഥിതിയും അറിയാം."
         : "For a complaint nobody is acting on. You can also file it online at cmo.kerala.gov.in and check its status there.",
      el("div", { class: "row wrap" },
        el("a", { class: "btn", href: "tel:1076" }, ic("phone", 20), t("call_btn")),
        el("a", { class: "btn", href: CMO_URL, target: "_blank", rel: "noopener" }, ic("link", 20), "cmo.kerala.gov.in"))),
    el("div", { class: "card person-card summary" }, el("div", { class: "person-head" }, ic("doc", 24), el("b", {}, t("summary_h"))),
      el("pre", { class: "case-summary" }, summary),
      el("div", { class: "row wrap" },
        el("button", { class: "chipbtn", type: "button", onclick: () => speak(summary.replace(/\n+/g, ". "), { force: true }) }, ic("play", 20), t("read_aloud")),
        el("button", { class: "chipbtn", type: "button", onclick: () => navigator.clipboard.writeText(summary).then(() => toast(t("copied")), () => toast(t("copy_fail"))) }, ic("copy", 20), t("copy_btn")))),
    el("p", { class: "note" }, t("not_linked")));
  $("#personSheet").hidden = false;
  narrate({ short: both("person_h"), ml: "ഇവിടെ നിങ്ങളുടെ പഞ്ചായത്ത് ഓഫീസ്, അക്ഷയ കേന്ദ്രം, 1076 ഹെൽപ്പ്‌ലൈൻ എന്നിവയുണ്ട്. നിങ്ങളുടെ ആവശ്യത്തിന്റെ ചുരുക്കവും ഉണ്ട്; അത് വായിച്ചു കേൾപ്പിക്കാം, അല്ലെങ്കിൽ കാണിക്കാം.",
    en: "Here are your panchayat office, an Akshaya centre and the 1076 helpline, with a short summary of your case to read out or show." });
}
/* File it yourself: where, the portal buttons, the details in the order the K-SMART form asks for them (each with Copy), the documents
   (ticks kept on this phone only) and the reference number the portal gives back. Built by the server (backend/filing.py). */
function openFiling(cid) {
  const c = (snap.cases || []).find(x => x.id === cid), p = c && c.filing;
  if (!p) return;
  closeHelp(); closeDisplay();
  const copy = (text) => el("button", { class: "chipbtn", type: "button", onclick: () => navigator.clipboard.writeText(text).then(() => toast(t("copied")), () => toast(t("copy_fail"))) }, ic("copy", 18), t("copy_btn"));
  const sec = (title, ...kids) => el("section", { class: "card filing-sec" }, el("h3", {}, title), ...kids);
  const dkey = "docs:" + sid + ":" + cid;
  let ticked = []; try { ticked = JSON.parse(store.get(dkey) || "[]"); } catch {}
  const docs = p.documents.map(d => {
    const box = el("input", { type: "checkbox", onchange: () => { ticked = box.checked ? [...new Set([...ticked, d.key])] : ticked.filter(k => k !== d.key); store.set(dkey, JSON.stringify(ticked)); } });
    box.checked = ticked.includes(d.key);
    return el("li", {}, el("label", { class: "doc-row" }, box, el("span", {}, L(d))));
  });
  const refBox = el("input", { type: "text", class: "ref-input", autocomplete: "off", spellcheck: "false", "aria-label": t("ref_h") });
  const saveRef = async () => {
    const v = refBox.value.trim(); if (!v) return refBox.focus();
    await turn({ action: "set_reference", case_id: cid, value: v }, { label: t("ref_h") + ": " + v, speakReply: false });
    toast(L(view.reply)); openFiling(cid);
  };
  refBox.addEventListener("keydown", e => { if (e.key === "Enter") saveRef(); });
  $("#filingBody").replaceChildren(
    el("p", { class: "note" }, lang === "ml" ? c.title_ml : c.title_en),
    sec(t("where_h"), el("p", {}, L(p.where)), p.portals.length ? el("div", { class: "row wrap" },
      p.portals.map(x => el("a", { class: "btn", href: x.url, target: "_blank", rel: "noopener" }, ic("link", 20), L(x)))) : ""),
    p.fields.length ? sec(t("fields_h"), el("ol", { class: "f-list" }, p.fields.map(f => {
      const v = L(f.value);
      return el("li", { class: "f-row" }, el("div", { class: "f-main" }, el("b", {}, L(f.label)),
        v ? el("div", { class: "f-val" + (f.key === "description" ? " long" : "") }, v) : el("div", { class: "note" }, f.hint ? L(f.hint) : "")), v ? copy(v) : "");
    }))) : "",
    sec(t("docs_h"), el("ul", { class: "doc-list" }, docs), el("p", { class: "note" }, t("docs_note"))),
    sec(t("ref_h"),
      p.reference ? el("p", {}, el("b", {}, t("ref_saved") + ": "), p.reference) : "",
      p.letter_status === "sent" && !p.reference ? el("p", { class: "note" }, t("sim_sent")) : "",
      p.can_record ? [el("p", {}, t("ref_ask")), el("div", { class: "ref-row" }, refBox, el("button", { class: "btn primary", type: "button", onclick: saveRef }, t("ref_save")))]
        : el("p", { class: "note" }, t("ref_first"))),
    el("p", { class: "note" }, t("files_nothing")),
    demoMode() ? el("button", { class: "btn cp-open", type: "button", onclick: () => { closeFiling(); openConcept(cid); } }, ic("doc", 22), t("cp_btn")) : "");
  $("#filingSheet").hidden = false;
}
const closeFiling = () => { $("#filingSheet").hidden = true; };

/* DEMO ONLY: what filing could look like once the department allows it. The form is filled in from the case, she says yes, reads out a
   one-time code, and a reference comes back. It all happens on this page: nothing is sent, saved or filed, and every step says so. */
let conceptState = null;
function openConcept(cid, step = "form") {
  const c = (snap.cases || []).find(x => x.id === cid);
  if (!c || !demoMode()) return;
  if (step === "form") conceptState = { cid, code: String(1000 + Math.floor(Math.random() * 9000)), ref: "CONCEPT-" + String(Math.floor(Math.random() * 900000) + 100000) };
  const st = conceptState, sv = (f) => (view.saved || []).find(x => x.field === f), slot = (k) => c.slots?.[k];
  const banner = el("div", { class: "cp-banner", role: "note" }, t("cp_banner"));
  const sec = (title, ...kids) => el("section", { class: "card filing-sec" }, el("h3", {}, title), ...kids);
  const body = $("#conceptBody");
  if (step === "form") {
    const ls = (c.letters || []).filter(l => l.status !== "cancelled"), L0 = ls[ls.length - 1];
    const role = sv("role")?.value?.en === "Caregiver / family" || /caregiver/i.test(sv("role")?.value?.en || "");
    const rows = [[t("cp_f_name"), L(sv("name")?.value)], [t("cp_f_lb"), L(sv("local_body")?.value)], [t("cp_f_as"), t(role ? "cp_other" : "cp_self")],
      [t("cp_f_pension"), L(slot("pension_type"))], [t("cp_f_office"), L(slot("office"))], [t("cp_f_issue"), lang === "ml" ? c.title_ml : c.title_en],
      [t("cp_f_desc"), L0 ? (lang === "en" && L0.body_en ? L0.body_en : L0.body) : "", true]].filter(r => r[1]);
    const docs = (c.filing?.documents || []).map(d => el("li", {}, L(d)));
    body.replaceChildren(banner, el("p", {}, t("cp_intro")),
      sec(t("cp_form_h"), el("ol", { class: "f-list" }, rows.map(([k, v, long]) => el("li", { class: "f-row" }, el("div", { class: "f-main" },
        el("b", {}, k), el("span", { class: "cp-tag" }, t("cp_filled")), el("div", { class: "f-val" + (long ? " long" : "") }, v))))),
        docs.length ? [el("h3", { class: "cp-sub" }, t("cp_f_docs")), el("ul", { class: "doc-list" }, docs)] : ""),
      el("p", { class: "cp-ask" }, t("cp_ask")),
      el("div", { class: "cp-acts" },
        el("button", { class: "btn primary xl", type: "button", onclick: () => openConcept(cid, "otp") }, ic("check", 22), t("cp_yes")),
        el("button", { class: "btn", type: "button", onclick: closeConcept }, t("cp_no"))));
    speak(t("cp_ask"));
  } else if (step === "otp") {
    const box = el("input", { type: "text", inputmode: "numeric", maxlength: "4", class: "ref-input cp-otp", autocomplete: "one-time-code", "aria-label": t("cp_otp_h") });
    const msg = el("p", { class: "cp-bad", role: "alert", hidden: true }, t("cp_otp_bad"));
    const go = () => { if (box.value.replace(/\D/g, "") === st.code) openConcept(cid, "done"); else { msg.hidden = false; speak(t("cp_otp_bad")); box.select(); } };
    box.addEventListener("keydown", e => { if (e.key === "Enter") go(); });
    body.replaceChildren(banner,
      sec(t("cp_otp_h"), el("p", {}, t("cp_otp_say")),
        el("div", { class: "cp-sms" }, el("small", {}, t("cp_otp_demo")), el("b", {}, st.code.split("").join(" "))),
        el("div", { class: "ref-row" }, box, el("button", { class: "btn primary", type: "button", onclick: go }, t("cp_otp_go"))), msg,
        el("p", { class: "note" }, t("cp_otp_note"))));
    speak(t("cp_otp_say")); setTimeout(() => box.focus(), 50);
  } else {
    body.replaceChildren(banner,
      sec(t("cp_done_h"), el("p", {}, t("cp_done_say")),
        el("div", { class: "cp-ref" }, el("small", {}, t("cp_ref")), el("b", {}, st.ref)),
        el("p", { class: "note" }, t("cp_done_note"))),
      el("button", { class: "btn primary xl", type: "button", onclick: closeConcept }, t("cp_close")));
    speak(t("cp_done_say"));
  }
  $("#conceptSheet").hidden = false; body.scrollTop = 0; $("#conceptSheet .sheetcard").scrollTop = 0;
}
function closeConcept() { $("#conceptSheet").hidden = true; conceptState = null; stopPlayback(); }
$("#conceptClose").onclick = closeConcept;
$("#conceptSheet").addEventListener("click", e => { if (e.target === $("#conceptSheet")) closeConcept(); });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#conceptSheet").hidden && $("#dialog").hidden) closeConcept(); });
$("#filingClose").onclick = closeFiling;
$("#filingSheet").addEventListener("click", e => { if (e.target === $("#filingSheet")) closeFiling(); });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#filingSheet").hidden) closeFiling(); });
function closePerson() { $("#personSheet").hidden = true; stopPlayback(); }
$("#personClose").onclick = closePerson;
$("#personSheet").addEventListener("click", e => { if (e.target === $("#personSheet")) closePerson(); });
addEventListener("keydown", e => { if (e.key !== "Escape") return; if (!$("#personSheet").hidden) closePerson(); else if (!$("#helpSheet").hidden) closeHelp(); });

/* ------------------------------------------------------------ boot */
/* ------------------------------------------------------------ sign in: phone number + SMS code (every step narrated) */
let phone = "", step = "phone", curNarr = null;
const pbox = $("#phoneBox"), cbox = $("#codeBox");
const grouped = (p) => p.replace(/(\d{5})(\d{5})/, "$1 $2");
function normalizePhone(raw) {
  let d = raw.replace(/\D/g, "");
  if (d.length === 12 && d.startsWith("91")) d = d.slice(2); else if (d.length === 11 && d.startsWith("0")) d = d.slice(1);
  return /^[6-9]\d{9}$/.test(d) ? d : null;
}
function showAccount() {
  const chip = $("#acctChip");
  if (chip) { chip.hidden = !account; chip.textContent = account === "demo" ? t("acct_demo_short") : `••• ${account}`; }
  const n = $("#acctWho"); if (!n) return;
  n.textContent = account ? (account === "demo" ? t("demo_acct") : `${t("signed_as")} ••• ${account}`) : "";
}
function setAccount(a) { account = a || ""; store.set("acct", account); showAccount(); }
function renderLoginText() { if (curNarr) $("#loginText").textContent = L(curNarr); }
function loginSay(n) { curNarr = n; renderLoginText(); return narrate(n); }
let loginErrN = null;                                   // kept so a language switch redraws the warning in the new language
function showErr(n) { loginErrN = n; $("#loginErr").textContent = L(n); narrate(n); }
function showLogin() {
  $("#splash").hidden = true; $("#login").hidden = false; phonePart = ""; setStep("phone");
  (engines ? Promise.resolve(engines) : api("/api/health", null, "GET").then(e => engines = e).catch(() => ({}))).then(loginNote);
}
function loginNote() { $("#loginNote").textContent = t(engines?.login === "sms" ? "login_note_sms" : "login_note"); }
function setStep(sname) {
  step = sname; $("#loginErr").textContent = ""; loginErrN = null;
  $("#stepPhone").hidden = sname !== "phone"; $("#stepConfirm").hidden = sname !== "confirm"; $("#stepCode").hidden = sname !== "code";
  if (sname === "phone") { loginSay(N.phone()); pbox.focus({ preventScroll: true }); }
  if (sname === "confirm") { $("#phoneShow").textContent = grouped(phone); loginSay(N.confirm(phone)); }
  if (sname === "code") { loginSay(smsMode() ? N.codeSent(phone) : N.codeSms()); cbox.focus({ preventScroll: true }); listenForSmsCode(); }
  drawSlots();
}
/* ---- number boxes: one box per digit (10 for the phone, 6 for the code). They fill as digits are typed or heard (live with the browser's
   speech engine, digit by digit when the server's transcript arrives). Tapping a box clears it and the digits after it, to say or type
   again from there. The real input sits under the boxes, so typing, pasting and screen readers work as before. */
const smsMode = () => (engines?.login === "sms") && !(phone in DEMO_NUMBERS);
const DEMO_NUMBERS = { "9000000001": 1, "9000000002": 1, "9000000003": 1 };
function slotDigits(box) { let d = box.value.replace(/\D/g, ""); if (box === pbox && d.length > 10 && d.startsWith("91")) d = d.slice(2); return d; }
function drawSlots(preview) {
  document.querySelectorAll(".slotwrap").forEach(w => {
    const box = $("#" + w.dataset.for), n = box === pbox ? 10 : 6, d = (preview && preview.box === box ? preview.d : slotDigits(box)).slice(0, n);
    const slots = w.querySelector(".slots");
    if (slots.children.length !== n) slots.replaceChildren(...Array.from({ length: n }, (_, i) => el("span", { class: "slot" + (box === pbox && (i === 5) ? " sep" : "") })));
    [...slots.children].forEach((sp, i) => {
      const was = sp.textContent; sp.textContent = d[i] || "";
      sp.classList.toggle("filled", !!d[i]); sp.classList.toggle("cur", i === d.length);
      if (d[i] && was !== d[i]) { sp.classList.remove("pop"); void sp.offsetWidth; sp.classList.add("pop"); }
    });
  });
}
async function fillSlots(box, digits) {              // a transcript arrived: the value is set at once; the boxes show the digits one by one
  const wrap = document.querySelector(`.slotwrap[data-for="${box.id}"]`);
  const shown = wrap ? [...wrap.querySelectorAll(".slot")].map(x => x.textContent).join("") : slotDigits(box);   // what is on screen (live digits too)
  const from = shown && digits.startsWith(shown) ? shown.length : 0;
  box.value = digits;
  for (let i = from; i < digits.length && !reduceMotion(); i++) { drawSlots({ box, d: digits.slice(0, i + 1) }); await new Promise(r => setTimeout(r, 90)); }
  drawSlots();
}
const reduceMotion = () => document.documentElement.dataset.motion === "off" || matchMedia("(prefers-reduced-motion: reduce)").matches;
function loginLive(text) {                           // the browser engine's live words: show the digits in the boxes as they are heard
  if (step !== "phone" && step !== "code") return;
  const box = step === "phone" ? pbox : cbox, base = step === "phone" ? phonePart : "", d = base + spokenDigits(text);
  drawSlots({ box, d });
  const full = step === "phone" ? normalizePhone(d.slice(0, 10)) : d.length >= 6;
  if (full && micState === "listening") setTimeout(() => { if (micState === "listening") finishListening("full"); }, 500);   // all digits heard: stop by itself
}
let phonePart = "";
document.querySelectorAll(".slotwrap").forEach(w => {
  const box = $("#" + w.dataset.for);
  box.addEventListener("input", () => { if (box === pbox) phonePart = ""; drawSlots(); });
  w.querySelector(".slots").addEventListener("click", (e) => {
    const sp = e.target.closest(".slot"); if (!sp) return box.focus();
    const i = [...sp.parentNode.children].indexOf(sp);
    box.value = slotDigits(box).slice(0, i); if (box === pbox) phonePart = box.value;
    drawSlots(); box.focus();
    if (i < slotDigits(box).length + 1) $("#loginHeard").textContent = t("slot_fix");
  });
});
/* Android Chrome: the SMS ends with "@site #123456", so the phone can offer to fill the code in by itself (WebOTP). */
let otpAbort = null;
function listenForSmsCode() {
  try { otpAbort?.abort(); } catch {}
  if (!smsMode() || !("OTPCredential" in window)) return;
  otpAbort = new AbortController();
  navigator.credentials.get({ otp: { transport: ["sms"] }, signal: otpAbort.signal })
    .then(o => { if (o?.code && step === "code") { fillSlots(cbox, o.code).then(verifyCode); } }).catch(() => {});
}
/* Sign in by voice: say the ten digits, say yes to the number read back, say the six digits of the code. */
const SPOKEN_DIGIT = {
  zero: 0, oh: 0, o: 0, one: 1, two: 2, three: 3, four: 4, for: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9,
  "പൂജ്യം": 0, "ഒന്ന്": 1, "ഒന്നു": 1, "രണ്ട്": 2, "രണ്ടു": 2, "മൂന്ന്": 3, "മൂന്നു": 3, "നാല്": 4, "നാലു": 4, "അഞ്ച്": 5, "അഞ്ചു": 5, "ആറ്": 6, "ആറു": 6,
  "ഏഴ്": 7, "ഏഴു": 7, "എട്ട്": 8, "എട്ടു": 8, "ഒമ്പത്": 9, "ഒൻപത്": 9, "ഒമ്പതു": 9, "ഒൻപതു": 9,
  poojyam: 0, onnu: 1, randu: 2, moonnu: 3, munnu: 3, naalu: 4, nalu: 4, anchu: 5, aaru: 6, aru: 6, ezhu: 7, ettu: 8, onpathu: 9, ombathu: 9 };
const MULT = { double: 2, triple: 3, "ഡബിൾ": 2, "ട്രിപ്പിൾ": 3 };
function spokenDigits(text) {
  const ml = "൦൧൨൩൪൫൬൭൮൯";
  let out = "", rep = 1;
  for (const raw of String(text || "").replace(/[൦-൯]/g, c => String(ml.indexOf(c))).toLowerCase().split(/[\s,.\-]+/)) {
    if (!raw) continue;
    if (/^\d+$/.test(raw)) { out += raw.repeat(rep); rep = 1; continue; }
    if (raw in MULT) { rep = MULT[raw]; continue; }
    if (raw in SPOKEN_DIGIT) { out += String(SPOKEN_DIGIT[raw]).repeat(rep); rep = 1; }
  }
  return out;
}
const SAYS_NO = /അല്ല|തെറ്റ്|വേണ്ട|മാറ്റ|\b(?:no|nope|wrong|change|not)\b|alla|thettu/i;
const SAYS_YES = /ശരി|അതെ|ഉവ്വ്|ഓകെ|അയയ്ക്ക|അയക്ക|\b(?:yes|yeah|yep|yup|correct|right|ok|okay|sure|send|go ahead)\b|sheri|athe|aanu/i;
function loginHeard(text, why) {
  const hint = $("#loginHeard");
  if (!text.trim()) {
    hint.textContent = ""; showErr(why === "error" ? N.noHear : N.noHear); typeInstead(); return;
  }
  hint.textContent = t("heard") + ": " + text;
  if (step === "phone") {
    let d = spokenDigits(text);
    if (!d) return showErr(N.badPhone);
    if (d.length > 10 && normalizePhone(d.slice(0, 10))) d = d.slice(0, 10);      // said twice, or a word after the number
    if (d.length < 10 && phonePart.length + d.length <= 10) d = phonePart + d;     // the number said in parts: "98470…", then "12345"
    phonePart = d.length < 10 ? d : "";
    fillSlots(pbox, d);
    const p = normalizePhone(d);
    if (!p) return d.length < 10 ? loginSay(N.moreDigits(d, 10 - d.length)) : showErr(N.badPhone);
    phone = p; return setStep("confirm");
  }
  if (step === "confirm") {
    if (SAYS_NO.test(text)) return setStep("phone");
    if (SAYS_YES.test(text)) return sendCode();
    return showErr(N.yesNo);
  }
  if (step === "code") {
    const d = spokenDigits(text).slice(0, 6);
    fillSlots(cbox, d);
    if (d.length !== 6) return showErr(N.badCode);
    return verifyCode();
  }
}
$("#phoneNext").onclick = () => {
  const p = normalizePhone(pbox.value); if (!p) return showErr(N.badPhone);
  phone = p; setStep("confirm");
};
async function sendCode() {
  if (sending) return;
  sending = true;
  try {
    if (!engines) engines = await api("/api/health", null, "GET").catch(() => ({}));
    await api("/api/auth/request", { phone });
    cbox.value = ""; setStep("code"); resendCountdown(30);
  } catch (e) {
    const b = e.body || {}, er = b.error;
    showErr(er === "phone" ? N.badPhone : er === "wait" ? N.smsWait(b.wait || 30) : er === "limit" ? N.smsLimit : er === "trial" ? N.smsTrial : er === "send" ? N.smsFail : N.network);
  } finally { sending = false; }
}
let sending = false, resendTimer = 0;
function resendCountdown(n) {
  const b = $("#resend"); clearInterval(resendTimer);
  if (!smsMode()) { b.disabled = false; b.textContent = t("login_resend"); return; }
  const tick = () => { if (n <= 0) { clearInterval(resendTimer); b.disabled = false; b.textContent = t("login_resend"); return; }
    b.disabled = true; b.textContent = t("resend_in").replace("{n}", n--); };
  tick(); resendTimer = setInterval(tick, 1000);
}
$("#loginBack").onclick = () => { $("#login").hidden = true; $("#splash").hidden = false; pbox.value = cbox.value = ""; stopPlayback(); narrate(N.splash()); };
$("#sendCode").onclick = sendCode; $("#resend").onclick = sendCode;
$("#changeNum").onclick = $("#changeNum2").onclick = () => setStep("phone");
async function verifyCode() {
  const code = cbox.value.replace(/\D/g, ""); if (code.length !== 6) return showErr(N.badCode);
  try {
    const r = await api("/api/auth/verify", { phone, code });
    wipePerson(); setAccount(r.last3); token = r.token; store.set("token", token); sid = r.session_id; store.set("sid", sid); view = r.view; snap = r; chatLog = [];
    cbox.value = ""; pbox.value = ""; enterApp(true);
  } catch (e) {
    const er = e.body && e.body.error;
    if (er === "wrong" || er === "tries" || er === "expired") { cbox.value = ""; drawSlots(); }
    showErr(er === "wrong" ? (smsMode() ? N.wrongCode : N.badCode) : er === "expired" ? N.codeOld : er === "tries" ? N.codeTries : er === "phone" ? N.badPhone : N.network);
  }
}
$("#codeGo").onclick = verifyCode;
pbox.addEventListener("keydown", e => { if (e.key === "Enter") $("#phoneNext").click(); });
cbox.addEventListener("keydown", e => { if (e.key === "Enter") verifyCode(); });
/* The speaker button repeats what THIS screen says (the welcome, or the current sign-in question), not the last thing said aloud,
   which could be a small confirmation such as "Text made smaller". */
const listenNarr = () => {
  const n = !$("#splash").hidden ? N.splash() : (!$("#login").hidden && curNarr) ? curNarr : lastNarr;
  if (n) speak(spoken(n), { force: true });
};
$("#loginListen").onclick = listenNarr;
document.querySelectorAll(".js-listen-splash").forEach(b => b.onclick = listenNarr);
/* Everything that belongs to one person lives in this browser only for as long as they are signed in. Signing out, switching to another
   account or losing the login wipes it, so the next person never sees the last person's chat or details. Language, text size, theme
   and voice are the device's own preferences and stay. */
function wipePerson() {
  try { Object.keys(localStorage).filter(k => k.startsWith("chat:")).forEach(k => localStorage.removeItem(k)); } catch {}
  store.del("sid"); store.del("token"); setAccount("");
  chatLog = []; lastN = -1; view = null; snap = {}; demoText = null;
  [pbox, cbox].forEach(b => { if (b) b.value = ""; }); phone = "";
}
$("#logoutBtn").onclick = async () => {
  if (!(await ask({ icon: "logout", title: t("logout"), body: t("logout_ask"), ok: t("logout"), cancel: t("cancel_btn") }))) return;
  try { await api("/api/auth/logout", {}); } catch {}
  token = null; wipePerson(); await narrate(N.loggedOut); location.reload();
};
$("#clockReset").onclick = () => demoMode() ? resetDemo() : $("#resetBtn").click();      // a demo's data is made up: one tap, no question
$("#famOn").onclick = () => { showTab("talk"); turn({ action: "enable_family" }, { label: t("fam_on_btn") }); };
$("#resetBtn").onclick = async () => {
  if (!(await ask({ icon: "reset", title: t("reset"), body: t("reset_ask"), ok: t("ok"), cancel: t("cancel_btn") }))) return;
  resetDemo();
};
async function resetDemo() {
  $("#settings").hidden = true;
  try {
    const r = await api("/api/demo/reset", {});
    store.del("chat:" + sid); sid = r.session_id; store.set("sid", sid); view = r.view; snap = r; chatLog = []; lastN = -1; demoText = null;
    saveLog(); addApp(view); applyStatic(); render(); renderCases(); renderFamily(); showTab("talk");
    toast(t("reset_done")); speakView(view);
  } catch { toast(t("type_now")); }
}

let demoText = null;
const closeDemo = () => { $("#demoSheet").hidden = true; };
$("#demoBtn").onclick = () => { $("#demoSheet").hidden = false; narrate(N.demoSheet); };
$("#demoClose").onclick = closeDemo;
$("#demoSheet").addEventListener("click", e => { if (e.target === $("#demoSheet")) closeDemo(); });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#demoSheet").hidden) closeDemo(); });
document.querySelectorAll("[data-who]").forEach(b => b.onclick = async () => {
  try {
    const r = await api("/api/auth/demo", { who: b.dataset.who });
    wipePerson(); setAccount("demo"); visit.set("demo", "1"); token = r.token; store.set("token", token); sid = r.session_id; store.set("sid", sid); view = r.view; snap = r; chatLog = []; demoText = null;
    enterApp("demo:" + b.dataset.who);
  } catch { toast(t("type_now")); }
});
/* First run: "Who is using this?" before signing in. The answer goes with the consent "yes", so the first question is not asked again. */
function openWho() { $("#whoSheet").hidden = false; narrate(N.who); $("#whoSheet .persona").focus(); }
const closeWho = () => { $("#whoSheet").hidden = true; };
document.querySelectorAll("[data-role]").forEach(b => b.onclick = () => { store.set("who", b.dataset.role); closeWho(); showLogin(); });
$("#whoClose").onclick = () => { closeWho(); narrate(N.splash()); };
$("#whoSheet").addEventListener("click", e => { if (e.target === $("#whoSheet")) closeWho(); });

/* First-run tour: three things, each pointed at (the microphone, Help, the tabs). Once per device; "Show me around again" is in Help. */
const TOUR = [
  { at: "#micBtn", ml: "മൈക്കിൽ തൊട്ട് സംസാരിക്കൂ. താഴെ എഴുതാനും പറ്റും.", en: "Tap the microphone and speak. You can also type below." },
  { at: "#helpBtn", ml: "എന്ത് പറയണമെന്ന് അറിയില്ലെങ്കിൽ സഹായം തൊടൂ, അല്ലെങ്കിൽ 'സഹായം' എന്ന് പറയൂ.", en: "Not sure what to say? Tap Help, or just say 'help'." },
  { at: ".tabs", ml: "നിങ്ങളുടെ ആവശ്യങ്ങളും കുടുംബത്തിനുള്ള വിവരങ്ങളും ഇവിടെയാണ്.", en: "Your cases and the family updates are here." },
];
let tourI = 0, tourEnd = null;
function tourShow() {
  const s = TOUR[tourI], r = $(s.at).getBoundingClientRect(), ring = $("#tourRing"), card = $("#tourCard");
  Object.assign(ring.style, { left: r.left - 6 + "px", top: r.top - 6 + "px", width: r.width + 12 + "px", height: r.height + 12 + "px" });
  $("#tourText").textContent = L(s);
  $("#tourStep").textContent = `${tourI + 1} / ${TOUR.length}`;
  $("#tourNext").textContent = t(tourI === TOUR.length - 1 ? "tour_done" : "tour_next");
  // the card goes below what it points at, else above, else beside it (the tabs are a tall column on wide screens), never over it
  Object.assign(card.style, { top: "", bottom: "", left: "", right: "", margin: "", maxHeight: "" });
  const ch = card.offsetHeight, cw = card.offsetWidth, below = innerHeight - r.bottom, above = r.top;
  const side = innerWidth - r.right >= cw + 24 ? "right" : r.left >= cw + 24 ? "left" : null;
  if (below >= ch + 24) card.style.top = Math.round(r.bottom + 16) + "px";
  else if (above >= ch + 24) card.style.bottom = Math.round(innerHeight - r.top + 16) + "px";
  else if (side) {
    card.style.top = Math.max(8, Math.round((innerHeight - ch) / 2)) + "px";
    card.style.maxHeight = innerHeight - 16 + "px";
    Object.assign(card.style, side === "right" ? { left: Math.round(r.right + 16) + "px", right: "auto", margin: "0" } : { right: Math.round(innerWidth - r.left + 16) + "px", left: "auto", margin: "0" });
  } else {                                                       // a small phone with the largest text: the bigger gap, the words scroll
    card.style.maxHeight = Math.max(below, above) - 24 + "px";
    if (below >= above) card.style.top = Math.round(r.bottom + 16) + "px"; else card.style.bottom = Math.round(innerHeight - r.top + 16) + "px";
  }
  narrate(s);
  $("#tourNext").focus();
}
function runTour() {
  return new Promise(res => { showTab("talk"); tourI = 0; tourEnd = res; $("#tour").hidden = false; tourShow(); });
}
function endTour() {
  $("#tour").hidden = true; store.set("tour", "done"); stopPlayback();
  const r = tourEnd; tourEnd = null; if (r) r();
}
$("#tourNext").onclick = () => (tourI < TOUR.length - 1 ? (tourI++, tourShow()) : endTour());
$("#tourSkip").onclick = endTour;
$("#tourAgain").onclick = () => { closeHelp(); runTour(); };
addEventListener("resize", () => { if (!$("#tour").hidden) tourShow(); });
addEventListener("keydown", e => { if (e.key !== "Escape") return; if (!$("#tour").hidden) endTour(); else if (!$("#whoSheet").hidden) closeWho(); });

async function enterApp(fresh) {
  $("#splash").hidden = true; $("#login").hidden = true; closeDemo();
  showTab("talk"); loadLog();
  if (!chatLog.length) { if (demoText) { chatLog.push({ role: "user", text: demoText }); saveLog(); demoText = null; } addApp(view); }
  applyStatic(); render(); renderCases(); renderFamily();
  if (location.hash.startsWith("#start=")) return startFromLink();        // came from the browser helper: go straight to that problem
  const last = [...chatLog].reverse().find(m => m.role !== "user");
  await narrate(String(fresh).startsWith("demo") ? (N.demoWho[String(fresh).split(":")[1]] || N.demoWho.fresh) : fresh ? N.welcome : N.welcomeBack);
  if (fresh && store.get("tour") !== "done") await runTour();       // first time on this device: show the three things first
  if (view?.ui?.kind === "letter") speakView(view); else speak(withOptions(last ? spoken(last) : spoken(view.reply), view));
}

async function boot() {
  applySize(); applyStatic(); showTab("talk");
  if (token) {
    try { const r = await api("/api/auth/me", null, "GET"); sid = r.session_id; store.set("sid", sid); view = r.view; snap = r; if (r.last3) setAccount(r.last3); }
    catch { token = null; store.del("token"); }
  }
  applyStatic();
  if (token && view) return enterApp(false);                        // signed in: straight to Talk (the home page is for people who are signed out)
  $("#splash").hidden = false;
  if (narrationOn) ttsFetch(spoken(N.splash()).replace(/\n+/g, ". ")).catch(() => {});     // ready before the first tap, so the welcome starts at once
  narrate(N.splash());
}
/* The browser helper's "Start this in Pension Sahayi" opens the app at #start=<problem>: the same as tapping that problem's card. A question
   still waiting for a yes (a letter offer) is answered "later" first, so it is kept and the new problem can start. */
async function startFromLink() {
  const m = location.hash.match(/^#start=([a-z_]+)$/); if (!m) return;
  const sit = SITUATIONS.find(x => x[0] === m[1]);
  if (!token || !view || !sid) return;                        // not signed in yet: the link stays until they are
  history.replaceState(null, "", location.pathname + location.search);
  if (sit) await startProblem(sit);
}
async function startProblem(sit) {
  showTab("talk"); closeHelp(); closeDisplay();
  if (view.stage === "proposal") await turn({ action: "later" }, { speakReply: false, label: t("later_lbl") });
  if (view.stage !== "idle") { toast(t("finish_first")); return; }
  await turn({ action: "pick", value: sit[0] }, { label: lang === "ml" ? sit[2] : sit[3] });
}

/* ------------------------------------------------------------ voice settings (the header button)
   A microphone for settings only: what is said goes to the settings commands (static/help.json), never to the conversation, so changing
   the text size or the colours does not leave a message in the chat or answer the question on the screen. It stops by itself as soon
   as a command is heard. */
function svIntent(text) {          // the whole sentence, else its parts ("അക്ഷരം വലുതാക്കൂ, അക്ഷരം വലുതാക്കൂ" or "ok bigger text")
  if (!text) return null;
  const whole = helpIntent(text); if (whole) return whole;
  const w = helpNorm(text).split(" ").slice(0, 16);              // any run of words: the command said twice, or with words around it
  for (let len = Math.min(6, w.length); len >= 1; len--)
    for (let i = 0; i + len <= w.length; i++) { const it = helpIntent(w.slice(i, i + len).join(" ")); if (it) return it; }
  return null;
}
function svLive(text) {
  $("#svHeard").textContent = text;
  if (!svIntent(text) || micState !== "listening" || !svMode) return;
  clearInterval(timer); phase = "idle";                    // a command is heard: act on it now, no need to wait for the full transcript
  try { if (rec) { const r = rec; rec = null; r.abort(); } if (sr) { const x = sr; sr = null; x.stopping = true; x.stop(); } } catch {}
  setMicState("idle"); svHeard(text);
}
function svHeard(text) {
  svMode = false; $("#setVoice").hidden = true; $("#setVoiceBtn").classList.remove("listening");
  const it = svIntent(text);
  if (!it) { toast(t("sv_miss"), 7000); speak(t("sv_miss")); return; }
  toast(t("sv_done") + (lang === "ml" ? it.ml : it.en), 3500);
  (HELP_DO[it.id] || openHelp)();
}
$("#setVoiceBtn").onclick = () => {
  if (playing) stopPlayback();
  if (micState === "listening") return finishListening("tap");
  if (busy || micState !== "idle") return;
  svMode = true; $("#svHeard").textContent = ""; $("#svTry").textContent = t("sv_try");
  startListening().then(() => { if (micState !== "listening") { svMode = false; $("#setVoice").hidden = true; } });
};

/* ------------------------------------------------------------ home-screen app
   The site can be added to a phone's home screen and opens full-screen like an app (manifest.webmanifest, sw.js). Settings shows an
   "Add to home screen" button when the browser offers it (Android Chrome), the three Safari steps on an iPhone, and nothing once
   it is already opened from the icon. The offline helper keeps only the app's own files, never conversations or sign-in. */
let installEvt = null;
const standalone = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
const isIOS = () => /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); installEvt = e; drawInstall(); });
addEventListener("appinstalled", () => { installEvt = null; drawInstall(); toast(t("inst_done"), 8000); speak(t("inst_done")); });
function drawInstall() {
  const box = $("#installSet"); if (!box) return;
  box.hidden = standalone();
  $("#installNote").textContent = t(isIOS() ? "inst_ios" : "inst_note");
  $("#iosSteps").hidden = !isIOS();
  $("#installBtn").hidden = isIOS();
}
async function installApp() {
  if (standalone()) return;
  if (isIOS()) { if ($("#settings").hidden) $("#profileBtn").click(); speak([t("inst_ios"), t("ios_1"), t("ios_2"), t("ios_3")].join(" ")); return; }
  if (!installEvt) { toast(t("inst_how"), 9000); speak(t("inst_how")); return; }
  installEvt.prompt();
  try { await installEvt.userChoice; } catch {}
  installEvt = null; drawInstall();
}
$("#installBtn").onclick = installApp;
drawInstall();

/* ------------------------------------------------------------ the practice portal, inside the app
   The made-up portal (/mock/portal) opens in a frame on the Portal tab. It comes from this same site, so the app can read the page,
   mark the box to use next, explain a status out loud and fill a box from the saved details, each only after a yes. It never presses a
   button on the portal and never fills passwords, codes, check boxes or declarations (the server also refuses those). */
let pgLast = null;
const pgFrame = () => $("#portalFrame");
const pgDoc = () => { try { return pgFrame().contentDocument; } catch { return null; } };
function openPortal() {
  const f = pgFrame();
  if (!f.dataset.ready) {
    f.dataset.ready = "1";
    f.addEventListener("load", portalLoaded);
    f.src = "/mock/portal/index.html";
  } else if (pgDoc()?.readyState === "complete" && !PG.cur) pgGuide();
}
function portalLoaded() {
  PG.cur = null; PG.tasks = []; $("#pgFill").hidden = true; pgLast = null; $("#pgStart").hidden = true;
  const d = pgDoc(); if (!d) return;
  const res = d.querySelector("#result");
  const main = d.querySelector("main");                 // the page changed by itself (a status appeared, a list of errors): guide its new state
  let tm = 0;
  if (main) new MutationObserver(() => { clearTimeout(tm); tm = setTimeout(() => { if (!PG.cur || PG.cur.kind === "press" || PG.cur.kind === "info" || d.body.dataset.step !== PG.step) pgGuide(); }, 400); })
    .observe(main, { childList: true, subtree: true });
  pgGuide();
}
function pgSay(text) { $("#pgText").textContent = text; if (document.body.dataset.tab === "portal") speak(text); }
function pgMark(el) {
  const d = pgDoc(); if (!d) return;
  d.querySelectorAll("[data-ps-mark]").forEach(e => { e.style.boxShadow = ""; delete e.dataset.psMark; });
  if (!el) return;
  el.dataset.psMark = "1"; el.style.boxShadow = "0 0 0 4px #F2B84B"; el.scrollIntoView({ block: "center", behavior: "smooth" });
}
function pgRead() {
  const d = pgDoc(), main = d?.querySelector("main") || d?.body; if (!main) return null;
  const labelOf = (el) => { const l = el.id && d.querySelector(`label[for="${el.id}"]`); return (l || el.closest("label"))?.innerText.trim() || el.name || ""; };
  const keyOf = (el) => el.id ? "#" + el.id : el.name ? `[name="${el.name}"]` : "";
  const seen = (el) => el.offsetParent !== null || el.type === "file";
  const fields = [...main.querySelectorAll("input, select, textarea")].filter(el => keyOf(el) && seen(el))
    .map(el => ({ key: keyOf(el), label: labelOf(el), type: el.tagName === "INPUT" ? el.type : el.tagName.toLowerCase(),
                  filled: el.type === "file" ? el.files.length > 0 : !!el.value, checked: !!el.checked,
                  options: el.tagName === "SELECT" ? [...el.options].map(o => o.text) : undefined }));
  const buttons = [...main.querySelectorAll("button")].filter(b => keyOf(b) && seen(b)).map(b => ({ key: keyOf(b), text: b.innerText.trim() }));
  const links = [...main.querySelectorAll("a[href]")].filter(a => keyOf(a) && seen(a)).map(a => ({ key: keyOf(a), text: a.innerText.trim(), href: a.getAttribute("href") }));
  const rows = [...main.querySelectorAll("table tr")].map(tr => [tr.querySelector("th")?.innerText.trim(), tr.querySelector("td")?.innerText.trim()]).filter(r => r[0] && r[1]);
  return { url: d.location.pathname, title: d.title, step: d.body.dataset.step || "", text: main.innerText.slice(0, 6000), fields, buttons, links, rows };
}
async function explainPortal() {
  const p = pgRead(); if (!p) return;
  $("#pgFill").hidden = true; $("#pgText").textContent = t("pg_reading");
  try {
    pgLast = await api("/api/page/explain", { session_id: sid, page: { url: p.url, title: p.title, text: p.text } });
    $("#pgStart").hidden = !pgLast.case_type || !SITUATIONS.some(x => x[0] === pgLast.case_type);
    pgMark(null);
    pgSay(lang === "ml" ? pgLast.ml : pgLast.en);
  } catch { pgSay(t("pg_failed")); }
}

/* The guided walk-through (the same steps the browser helper uses, from /api/page/guide): one small step at a time. A saved detail is
   offered with yes / no; a value she says is read back before it is filled; what only she may do (a file, the declaration, a code, a button)
   is pointed at and left to her. Her spoken or typed reply comes in through portalCommand. */
const PG = { tasks: [], cur: null, mode: "", value: null, gen: 0 };
const el2 = (tag, text) => el(tag, {}, text);
async function pgGuide() {
  const gen = ++PG.gen, p = pgRead(); if (!p) return;
  let g; try { g = await api("/api/page/guide", { session_id: sid, page: p }); } catch { return pgSay(t("pg_failed")); }
  if (gen !== PG.gen) return;
  PG.tasks = g.tasks || []; PG.step = p.step; $("#pgStart").hidden = true;
  pgNext(g.intro ? L(g.intro) + " " : "");
}
function pgBox(value, buttons) {
  const box = $("#pgFill"); box.hidden = !value && !buttons.length;
  box.replaceChildren(...(value ? [el2("small", value.label), el2("b", value.text)] : []),
    el("div", { class: "row wrap" }, ...buttons.map(([label, fn, primary]) => el("button", { class: "btn" + (primary ? " primary" : ""), type: "button", onclick: fn }, label))));
}
function pgNext(prefix = "") {
  const task = PG.tasks.shift(); PG.cur = task || null; PG.mode = ""; PG.value = null;
  const d = pgDoc();
  pgMark(task?.key ? d?.querySelector(task.key) : null);
  if (!task) { pgBox(null, []); return pgSay(prefix + t("pg_pagedone")); }
  const text = prefix + L(task.say);
  if (task.kind === "info") {
    if (task.case_type && SITUATIONS.some(x => x[0] === task.case_type)) { pgLast = { case_type: task.case_type }; $("#pgStart").hidden = false; }
    return PG.tasks.length ? pgNext(text + " ") : (pgBox(null, []), pgSay(text));
  }
  if (task.kind === "press") { pgBox(null, []); return pgSay(text); }
  const yes = [t("pg_yes"), () => pgAnswer("yes"), true], skip = [t("pg_skip"), () => pgAnswer("skip")];
  if (task.kind === "offer") pgBox({ label: L(task.name) || task.label, text: L(task.value) }, [yes, [t("pg_no"), () => pgAnswer("no")], skip]);
  else if (task.kind === "speak") pgBox(null, [skip]);
  else if (task.kind === "self") pgBox(null, [[t("pg_didit"), () => pgAnswer("yes"), true]]);
  else pgBox(null, [[t("pg_open"), () => pgAnswer("yes"), true], [t("pg_notnow"), () => pgAnswer("no")]]);
  pgSay(text);
}
function pgFillBox(key, v) {
  const box = pgDoc()?.querySelector(key);
  if (!box || /^(password|hidden|checkbox|radio|submit|button|file)$/i.test(box.type || "") || /otp|code|password/i.test(box.name + " " + box.id)) return false;
  if (box.tagName === "SELECT") {
    const o = [...box.options].find(o => o.text.toLowerCase() === v.toLowerCase()) || [...box.options].find(o => o.value && v.toLowerCase().includes(o.text.toLowerCase()));
    if (!o) return false;
    box.value = o.value;
  } else box.value = v;
  box.dispatchEvent(new Event("input", { bubbles: true })); box.dispatchEvent(new Event("change", { bubbles: true }));
  box.removeAttribute("aria-invalid"); box.style.outline = "3px solid #1F6F4A"; box.style.outlineOffset = "2px";
  return true;
}
function pgAnswer(a) {
  const task = PG.cur; if (!task) return;
  const ask = () => { PG.mode = "value"; pgBox(null, [[t("pg_skip"), () => pgAnswer("skip")]]); pgSay(L(task.ask) || L(task.say)); };
  if (PG.mode === "confirm") return a === "yes" ? (pgFillBox(task.key, PG.value), pgNext(t("pg_filled") + " ")) : ask();
  if (a === "skip") return pgNext(t("pg_skipped") + " ");
  if (task.kind === "offer") return a === "yes" ? (pgFillBox(task.key, task.value.en || task.value.ml), pgNext(t("pg_filled") + " ")) : ask();
  if (task.kind === "link") {
    if (a === "yes" && task.href) { pgFrame().src = new URL(task.href, pgDoc().location.href).pathname + new URL(task.href, pgDoc().location.href).search; return; }
    return pgNext();
  }
  if (task.kind === "start") { if (a === "yes") startFromPortal(); return pgNext(); }
  if (task.kind === "self") return pgNext();
  if (task.kind === "speak") return ask();
}
async function pgHeard(text) {
  const task = PG.cur; if (!task) return false;
  const asked = PG.mode === "value" || task.kind === "speak" && !PG.mode ? { ...task, kind: "speak" } : PG.mode === "confirm" ? { kind: "confirm" } : task;
  let r; try { r = await api("/api/page/heard", { session_id: sid, task: asked, text }); } catch { return true; }
  if (r.secret) { pgSay(t("pg_nosecret")); return true; }
  if (r.value != null) {
    PG.mode = "confirm"; PG.value = r.value;
    pgBox({ label: L(task.name) || task.label, text: r.value }, [[t("pg_right"), () => pgAnswer("yes"), true], [t("pg_wrong"), () => pgAnswer("no")]]);
    pgSay(L(r.say)); return true;
  }
  if (r.answer) { pgAnswer(r.answer); return true; }
  pgSay(L(r.retry) || t("pg_again")); return true;
}
async function fillPortal() { pgGuide(); }
function startFromPortal() {
  const sit = SITUATIONS.find(x => x[0] === pgLast?.case_type);
  if (sit) startProblem(sit);
}
/* Said (or typed) while the Portal tab is open: first the answer to the step being asked; otherwise read, guide / fill, get the letter, or
   open a portal page. Anything else gets the list of what can be said here (spoken commands like "bigger text" still work everywhere). */
function portalCommand(text) {
  const n = text.toLowerCase().normalize("NFC");
  if (PG.cur && PG.cur.kind !== "press" && PG.cur.kind !== "info") { pgHeard(text); return true; }
  if (/read|explain|what does|vaayi|vayi|വായിച്ച|വായിക്ക|എന്താണ്|parayu|പറഞ്ഞു തരൂ/.test(n)) { explainPortal(); return true; }
  if (/fill|guide|help me|my details|ente vivarangal|vivarangal|പൂരിപ്പ|ചേർക്ക|വിവരങ്ങൾ|സഹായിക്ക/.test(n)) { pgGuide(); return true; }
  if (/letter|start|kathu|കത്ത്|തുടങ്ങ/.test(n) && pgLast?.case_type) { startFromPortal(); return true; }
  if (/correction|thiruth|തിരുത്ത/.test(n)) { pgFrame().src = "/mock/portal/correction.html"; return true; }
  if (/status|nila|നില/.test(n)) { pgFrame().src = "/mock/portal/index.html"; return true; }
  pgSay(t("pg_say")); return true;
}
$("#pgRead").onclick = explainPortal;
$("#pgFillBtn").onclick = fillPortal;
$("#pgStart").onclick = startFromPortal;
addEventListener("hashchange", () => startFromLink());
$("#startBtn").onclick = () => (token ? enterApp(false) : openWho());
boot().catch(() => { $("#splashText").textContent = "Server not reachable. Please reload."; });
