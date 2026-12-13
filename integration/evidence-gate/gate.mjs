/* Reference metadata gate. Not an authorization service; trusted server records only. */
export function decideUse(record, purpose) {
  const deny = reason => ({status:"deny", reason});
  const hold = reason => ({status:"hold", reason});
  const plain = x => x !== null && typeof x === "object" && !Array.isArray(x) &&
    (Object.getPrototypeOf(x) === Object.prototype || Object.getPrototypeOf(x) === null);
  const own = (o,k) => Object.hasOwn(o,k) ? o[k] : undefined;
  const nonblank = x => typeof x === "string" && x.trim().length > 0;
  const purposes = ["public_display","shared_index","model_training","historical_benchmark"];
  const classes = ["historical","scholarly","religious","fictional","synthetic"];
  if (!purposes.includes(purpose)) return deny("unknown_purpose");
  if (!plain(record) || own(record,"schema_version") !== 1) return deny("invalid_record");
  if (own(record,"scope") !== "public" || own(record,"lineage_scope") !== "public")
    return deny("nonpublic_or_unknown_lineage");
  if (own(record,"rights_status") === "revoked" || own(record,"review_status") === "rejected")
    return deny("revoked_or_rejected");
  const permissions = own(record,"permissions");
  if (!plain(permissions) || own(permissions,purpose) !== true)
    return deny("purpose_permission_missing");
  if (!classes.includes(own(record,"evidence_class"))) return hold("unknown_evidence_class");
  if (purpose === "model_training" && own(record,"training_authorization") !== true)
    return deny("training_authorization_missing");
  if (purpose === "historical_benchmark") {
    if (own(record,"evidence_class") !== "historical") return deny("not_historical");
    if (own(record,"reference_status") !== "verified") return hold("reference_unverified");
  }
  const fields = ["record_id","source_ref","catalog_revision","rights_ref","review_ref"];
  if (fields.some(k => !nonblank(own(record,k))) ||
      typeof own(record,"asset_sha256") !== "string" ||
      !/^[a-f0-9]{64}$/.test(own(record,"asset_sha256")))
    return hold("metadata_incomplete");
  if (own(record,"provenance_status") !== "verified" ||
      own(record,"rights_status") !== "verified" ||
      own(record,"review_status") !== "accepted")
    return hold("verification_incomplete");
  return {status:"eligible_for_review",reason:"metadata_gate_passed"};
}
