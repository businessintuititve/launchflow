#!/bin/bash
# Seed test patients with comprehensive clinical data into OpenMRS

BASE_URL="https://localhost:8443/openmrs/ws/rest/v1"
AUTH="superman:Admin123"

echo "=== Seeding Test Patients ==="

# Get identifier type UUID
ID_TYPE=$(curl -sk -u $AUTH "$BASE_URL/patientidentifiertype?v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'])" 2>/dev/null)
echo "Using identifier type: $ID_TYPE"

# Get location UUID for encounters
LOCATION=$(curl -sk -u $AUTH "$BASE_URL/location?v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'])" 2>/dev/null)
echo "Using location: $LOCATION"

# Get provider UUID
PROVIDER=$(curl -sk -u $AUTH "$BASE_URL/provider?v=full" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['uuid'])" 2>/dev/null)
echo "Using provider: $PROVIDER"

# Create Patient 1: Emily Nguyen
echo "Creating Patient 1: Emily Nguyen..."
P1=$(curl -sk -u $AUTH -X POST "$BASE_URL/patient" \
  -H "Content-Type: application/json" \
  -d "{
    \"person\": {
      \"names\": [{\"givenName\": \"Emily\", \"familyName\": \"Nguyen\"}],
      \"gender\": \"F\",
      \"birthdate\": \"1994-03-15\",
      \"addresses\": [{\"address1\": \"123 Main St\", \"cityVillage\": \"Seattle\", \"stateProvince\": \"WA\"}]
    },
    \"identifiers\": [{\"identifier\": \"EMI001\", \"identifierType\": \"$ID_TYPE\"}]
  }" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uuid', ''))" 2>/dev/null)
echo "Patient 1 UUID: $P1"

# Create Patient 2: James Rodriguez
echo "Creating Patient 2: James Rodriguez..."
P2=$(curl -sk -u $AUTH -X POST "$BASE_URL/patient" \
  -H "Content-Type: application/json" \
  -d "{
    \"person\": {
      \"names\": [{\"givenName\": \"James\", \"familyName\": \"Rodriguez\"}],
      \"gender\": \"M\",
      \"birthdate\": \"1982-07-22\",
      \"addresses\": [{\"address1\": \"456 Oak Ave\", \"cityVillage\": \"Tacoma\", \"stateProvince\": \"WA\"}]
    },
    \"identifiers\": [{\"identifier\": \"JAM002\", \"identifierType\": \"$ID_TYPE\"}]
  }" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uuid', ''))" 2>/dev/null)
echo "Patient 2 UUID: $P2"

# Create Patient 3: Sarah Chen
echo "Creating Patient 3: Sarah Chen..."
P3=$(curl -sk -u $AUTH -X POST "$BASE_URL/patient" \
  -H "Content-Type: application/json" \
  -d "{
    \"person\": {
      \"names\": [{\"givenName\": \"Sarah\", \"familyName\": \"Chen\"}],
      \"gender\": \"F\",
      \"birthdate\": \"2001-11-08\",
      \"addresses\": [{\"address1\": \"789 Pine Rd\", \"cityVillage\": \"Bellevue\", \"stateProvince\": \"WA\"}]
    },
    \"identifiers\": [{\"identifier\": \"SAR003\", \"identifierType\": \"$ID_TYPE\"}]
  }" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uuid', ''))" 2>/dev/null)
echo "Patient 3 UUID: $P3"

# Create Patient 4: Michael Johnson
echo "Creating Patient 4: Michael Johnson..."
P4=$(curl -sk -u $AUTH -X POST "$BASE_URL/patient" \
  -H "Content-Type: application/json" \
  -d "{
    \"person\": {
      \"names\": [{\"givenName\": \"Michael\", \"familyName\": \"Johnson\"}],
      \"gender\": \"M\",
      \"birthdate\": \"1975-05-30\",
      \"addresses\": [{\"address1\": \"321 Elm St\", \"cityVillage\": \"Renton\", \"stateProvince\": \"WA\"}]
    },
    \"identifiers\": [{\"identifier\": \"MIC004\", \"identifierType\": \"$ID_TYPE\"}]
  }" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uuid', ''))" 2>/dev/null)
echo "Patient 4 UUID: $P4"

# Create Patient 5: Lisa Anderson
echo "Creating Patient 5: Lisa Anderson..."
P5=$(curl -sk -u $AUTH -X POST "$BASE_URL/patient" \
  -H "Content-Type: application/json" \
  -d "{
    \"person\": {
      \"names\": [{\"givenName\": \"Lisa\", \"familyName\": \"Anderson\"}],
      \"gender\": \"F\",
      \"birthdate\": \"1988-09-12\",
      \"addresses\": [{\"address1\": \"654 Maple Dr\", \"cityVillage\": \"Kirkland\", \"stateProvince\": \"WA\"}]
    },
    \"identifiers\": [{\"identifier\": \"LIS005\", \"identifierType\": \"$ID_TYPE\"}]
  }" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uuid', ''))" 2>/dev/null)
echo "Patient 5 UUID: $P5"

echo ""
echo "=== Patients Created Successfully ==="
echo "P1: $P1"
echo "P2: $P2"
echo "P3: $P3"
echo "P4: $P4"
echo "P5: $P5"
