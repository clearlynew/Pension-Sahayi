# Kerala local bodies

`kerala_local_bodies.json`: 1,034 local self-government bodies of Kerala used by the place picker (`backend/places.py`).

- 941 grama panchayats and 87 municipalities: names (English and Malayalam) and districts from **Wikidata** (CC0, public domain),
  fetched with SPARQL. The counts match the official figures. Malayalam word-final letters were normalised to modern chillu forms.
- 6 corporations (Thiruvananthapuram, Kollam, Kochi, Thrissur, Kozhikode, Kannur) added by hand.
- Four panchayats had no district in Wikidata (Anakkayam, Vallikkunnu, Vazhikkadavu: Malappuram; Kadavallur: Thrissur); filled by hand.
- Block and district panchayats are left out: welfare pensions are handled by the grama panchayat, municipality or corporation.

Check against the Local Self Government Department's list before relying on it for anything official.
