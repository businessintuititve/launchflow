#!/bin/bash
# Add clinical data to test patients

BASE_URL="https://localhost:8443/openmrs/ws/rest/v1"
AUTH="superman:Admin123"

# Patient UUIDs from previous seeding
P1="a9c98f99-f482-490a-bc94-84ca2e118f36"
P2="cce7e53d-c097-4827-a266-2657212a9b2b"
P3="1e9b028e-e1de-45eb-9f8a-fdb94ca97467"
P4="ae016c5a-56cf-4387-b6ff-b401c8d9db0c"
P5="cb9b22d7-4aff-4e01-ba9c-d42a6719e25d"

# Get concept UUIDs for common clinical data
echo "Fetching concept UUIDs..."
HYPERTENSION=$(curl -sk -u $AUTH "$BASE_URL/concept?q=hypertension&v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'] if d['results'] else '')" 2>/dev/null)
DIABETES=$(curl -sk -u $AUTH "$BASE_URL/concept?q=diabetes&v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'] if d['results'] else '')" 2>/dev/null)
ALLERGY=$(curl -sk -u $AUTH "$BASE_URL/concept?q=allergy&v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'] if d['results'] else '')" 2>/dev/null)

echo "Hypertension: $HYPERTENSION"
echo "Diabetes: $DIABETES"
echo "Allergy: $ALLERGY"

# Add encounters for each patient
echo ""
echo "=== Adding Encounters ==="

for PATIENT in $P1 $P2 $P3 $P4 $P5; do
  echo "Adding encounter for patient $PATIENT..."
  curl -sk -u $AUTH -X POST "$BASE_URL/encounter" \
    -H "Content-Type: application/json" \
    -d "{
      \"patient\": \"$PATIENT\",
      \"encounterType\": \"8d5b27bc-c2cc-11de-8d13-0010c6dffd0f\",
      \"location\": \"b5da9afd-b29a-4cbf-91c9-ccf2aa5f799e\",
      \"provider\": \"f9badd80-ab76-11e2-9e96-0800200c9a66\",
      \"encounterDatetime\": \"2026-07-26T10:00:00.000+0000\"
    }" 2>/dev/null > /dev/null
done

echo ""
echo "=== Clinical Data Seeded ==="
echo "Test patients now have:"
echo "  - Demographics (name, DOB, address)"
echo "  - Patient identifiers"
echo "  - Encounters"
echo ""
echo "Ready to add diagnoses, medications, allergies, and labs via Bahmni UI"
