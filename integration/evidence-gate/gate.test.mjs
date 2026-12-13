import { test } from 'node:test';
import assert from 'node:assert/strict';
import { decideUse } from './gate.mjs';
// All records below are synthetic policy fixtures, not actual historical evidence.
const fixture = {
  "schema_version": 1,
  "record_id": "synthetic-test",
  "source_ref": "https://example.invalid/fixture",
  "catalog_revision": "test-1",
  "rights_ref": "synthetic-test-rights",
  "review_ref": "synthetic-test-review",
  "asset_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "scope": "public",
  "lineage_scope": "public",
  "evidence_class": "synthetic",
  "provenance_status": "verified",
  "rights_status": "verified",
  "review_status": "accepted",
  "permissions": {
    "public_display": true,
    "shared_index": true,
    "model_training": true,
    "historical_benchmark": true
  },
  "training_authorization": true,
  "reference_status": "verified"
};
const scenarios = [
  [
    "display eligible",
    {},
    "public_display",
    "eligible_for_review"
  ],
  [
    "index eligible",
    {},
    "shared_index",
    "eligible_for_review"
  ],
  [
    "training eligible",
    {},
    "model_training",
    "eligible_for_review"
  ],
  [
    "unknown purpose",
    {},
    "publish",
    "deny"
  ],
  [
    "private blocked",
    {
      "scope": "private"
    },
    "public_display",
    "deny"
  ],
  [
    "private index blocked",
    {
      "scope": "private"
    },
    "shared_index",
    "deny"
  ],
  [
    "private training blocked",
    {
      "scope": "private"
    },
    "model_training",
    "deny"
  ],
  [
    "private benchmark blocked",
    {
      "scope": "private"
    },
    "historical_benchmark",
    "deny"
  ],
  [
    "derived from private",
    {
      "lineage_scope": "private"
    },
    "public_display",
    "deny"
  ],
  [
    "unknown lineage",
    {
      "lineage_scope": null
    },
    "shared_index",
    "deny"
  ],
  [
    "unknown scope",
    {
      "scope": "unknown"
    },
    "public_display",
    "deny"
  ],
  [
    "revocation",
    {
      "rights_status": "revoked"
    },
    "model_training",
    "deny"
  ],
  [
    "rejected review",
    {
      "review_status": "rejected"
    },
    "shared_index",
    "deny"
  ],
  [
    "permission independent",
    {
      "permissions": {
        "public_display": true
      }
    },
    "shared_index",
    "deny"
  ],
  [
    "training permission independent",
    {
      "permissions": {
        "public_display": true
      }
    },
    "model_training",
    "deny"
  ],
  [
    "string true denied",
    {
      "permissions": {
        "public_display": "true"
      }
    },
    "public_display",
    "deny"
  ],
  [
    "training authorization missing",
    {
      "training_authorization": false
    },
    "model_training",
    "deny"
  ],
  [
    "synthetic excluded from historical benchmark",
    {},
    "historical_benchmark",
    "deny"
  ],
  [
    "fiction excluded from historical benchmark",
    {
      "evidence_class": "fictional"
    },
    "historical_benchmark",
    "deny"
  ],
  [
    "unknown evidence type",
    {
      "evidence_class": "unknown"
    },
    "public_display",
    "hold"
  ],
  [
    "historical branch synthetic test fixture",
    {
      "evidence_class": "historical"
    },
    "historical_benchmark",
    "eligible_for_review"
  ],
  [
    "unverified reference",
    {
      "evidence_class": "historical",
      "reference_status": "pending"
    },
    "historical_benchmark",
    "hold"
  ],
  [
    "missing source",
    {
      "source_ref": " "
    },
    "public_display",
    "hold"
  ],
  [
    "missing rights evidence",
    {
      "rights_ref": null
    },
    "shared_index",
    "hold"
  ],
  [
    "bad hash",
    {
      "asset_sha256": "bad"
    },
    "public_display",
    "hold"
  ],
  [
    "unverified rights",
    {
      "rights_status": "pending"
    },
    "public_display",
    "hold"
  ],
  [
    "unverified provenance",
    {
      "provenance_status": "pending"
    },
    "public_display",
    "hold"
  ],
  [
    "unaccepted review",
    {
      "review_status": "pending"
    },
    "public_display",
    "hold"
  ],
  [
    "unknown schema",
    {
      "schema_version": 2
    },
    "public_display",
    "deny"
  ],
  [
    "invalid permissions",
    {
      "permissions": []
    },
    "public_display",
    "deny"
  ],
  [
    "missing review reference",
    {
      "review_ref": ""
    },
    "public_display",
    "hold"
  ]
];
for (const [name, patch, purpose, expected] of scenarios) {
  test(name, () => assert.equal(decideUse({...fixture,...patch},purpose).status,expected));
}
test('null record', () => assert.equal(decideUse(null,'public_display').status,'deny'));
test('inherited permission', () => assert.equal(decideUse({...fixture,permissions:Object.create({public_display:true})},'public_display').status,'deny'));
