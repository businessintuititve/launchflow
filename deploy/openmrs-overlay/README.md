# CareOS OpenMRS overlay (production package)

This package turns a stock Bahmni/OpenMRS deployment into the "no-login patient
list → patient record → CareOS relational chart" demo. It includes the
relational chart UI, an iframe dashboard tab, an onboarding bot, a floating
launcher, a default "All Patients" search, and a test-account pre-fill.

## Contents

```
.
├── overlay.env                # template configuration (edit before apply)
├── apply.py                   # one-shot idempotent deploy
├── verify.py                  # post-deploy checks
├── assets/
│   ├── careos/
│   │   ├── relational.html.tmpl      # main chart page
│   │   ├── wrapper.html.tmpl         # tab-level wrapper
│   │   ├── instruction-bot.html      # original bot HTML
│   │   └── variants/                 # HAPI FHIR, Epic FHIR alternatives
│   ├── snippets/
│   │   ├── home-redirect.html        # skip app-launcher, land on patient list
│   │   ├── home-login-prefill.html.tmpl  # demo credential pre-fill
│   │   ├── clinical-bot.html         # CTA-only onboarding wizard
│   │   └── clinical-launcher.html.tmpl   # floating "CareOS Relational View" button
│   ├── config/
│   │   └── dashboard-careos-tab.json # sample dashboard tab fragment
│   └── sql/
│       └── allpatients.sql           # OpenMRS global_property for the All Patients search
└── _provenance/                 # rescued copies of currently deployed files
```

## Prepare

1. Copy the template env and fill in production values:

```bash
cp overlay.env overlay.env.local
```

Edit `overlay.env.local`. At minimum set:

- `CAREOS_API_BASE` — the CareOS backend (e.g. `https://careos.yoursite.com`)
- `CAREOS_ORG_ID` — the OpenMRS `Organization` id in the CareOS DB
- `CAREOS_CONFIG_URL` — config-volume path where `relational.html` is served
  (default `/bahmni_config/openmrs/apps/clinical/careos`)
- `CAREOS_PREFILL_LOGIN` — set `false` in production to remove demo credential
  pre-fill

2. Make sure the OpenMRS/Bahmni stack is running:

```bash
docker compose ps
```

## Apply

Run from this directory as the user that owns the Docker socket:

```bash
python3 apply.py --env overlay.env.local
```

`apply.py` does the following in order:

1. Renders `relational.html` from `.tmpl` using your env values and copies all
   `careos/` assets into the config volume.
2. Patches `home/index.html` with the app-launcher redirect and optional
   login pre-fill.
3. Patches `clinical/index.html` with the onboarding bot and floating launcher.
4. Updates `clinical/extension.json` to make "All Patients" the default tab and
   to use the `allPatientsList` SQL search handler.
5. Updates `clinical/dashboard.json` to add a "CareOS Relational" tab.
6. Applies `allpatients.sql` to the OpenMRS MySQL database.

The script is idempotent; re-run it after any container recreate or Bahmni
config container restart.

## Verify

```bash
python3 verify.py
```

Checks every invariant:

- HTML injection markers are present
- `relational.html` defaults match the env
- launcher uses the configured `orgId`
- `All Patients` tab is order 0 with the custom SQL search handler
- `careosRelational` tab exists in `dashboard.json`
- `emrapi.sqlSearch.allPatientsList` global property is set in MySQL

## Restart

If `home/index.html` or `clinical/index.html` changed, reload Apache:

```bash
docker exec <BAHMNI_WEB_CONTAINER> httpd -k graceful
```

No web restart is usually needed because the files are served statically,
though `bahmni-web` may need a hard restart for config volume changes to be
re-read depending on caching.

## Container recreation recovery

The `bahmni-standard-bahmni-config-1` container re-seeds `extension.json` and
`dashboard.json` into the config volume on every start. If you recreate the
stack, simply re-run `apply.py` to re-apply the overlay.

The HTML patches are in the `bahmni-web` image layer, so they also revert on a
container recreate unless `apply.py` is re-run.

## Production checklist

- [ ] `CAREOS_PREFILL_LOGIN=false` in `overlay.env.local`
- [ ] Real clinician accounts exist and have `app:clinical` privilege
- [ ] `CAREOS_ORG_ID` maps to a real OpenMRS `Organization` in the CareOS DB
- [ ] `CAREOS_API_BASE` is HTTPS and CORS-allowed by the OpenMRS proxy
- [ ] OpenMRS FHIR2 endpoint reachable and `Organization.fhir_base_url` correct
- [ ] Backups `.tmp_*` files are cleaned up after successful deploy
- [ ] `overlay.env.local` is not committed to git
