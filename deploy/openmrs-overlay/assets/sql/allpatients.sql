-- CareOS: global property used by the Bahmni "All Patients" search handler.
-- This SQL is idempotent (INSERT ... ON DUPLICATE KEY UPDATE) and can be
-- applied directly against the OpenMRS MySQL database.

INSERT INTO global_property (property, property_value, uuid, description)
VALUES (
  'emrapi.sqlSearch.allPatientsList',
  'select distinct concat(pn.given_name, " ", ifnull(pn.family_name,"")) as name, primaryIdentifier.identifier as identifier, concat("", p.uuid) as uuid from patient pt join person p on p.person_id = pt.patient_id and p.voided = 0 join person_name pn on pn.person_id = p.person_id and pn.voided = 0 join (select pri.patient_id, pri.identifier from patient_identifier pri join patient_identifier_type pit on pri.identifier_type = pit.patient_identifier_type_id join global_property gp on gp.property="bahmni.primaryIdentifierType" and gp.property_value=pit.uuid where pri.voided = 0) primaryIdentifier on pt.patient_id = primaryIdentifier.patient_id where pt.voided = 0 order by name limit 200',
  UUID(),
  'CareOS: all patients list for clinician landing'
)
ON DUPLICATE KEY UPDATE property_value = VALUES(property_value), description = VALUES(description);

SELECT property, CHAR_LENGTH(property_value) AS len FROM global_property WHERE property='emrapi.sqlSearch.allPatientsList';
