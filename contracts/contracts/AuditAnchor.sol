// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * CareOS Audit Anchor
 *
 * Publishes the head hash (or Merkle root) of the off-chain, SHA-256
 * hash-chained relay audit log to a public chain, so tamper-evidence becomes
 * externally verifiable rather than only self-attested.
 *
 * PHI never touches the chain. Only:
 *   - root      the audit chain head `hash_self` (or a Merkle root over a range)
 *   - fromId    first audit row id covered by this anchor (inclusive)
 *   - toId      last audit row id covered by this anchor (inclusive)
 *   - count     number of rows covered
 *
 * Anyone can read anchors; only the platform address can write them.
 */
contract AuditAnchor {

    event AuditAnchored(
        uint256 indexed index,
        bytes32 indexed root,
        uint64 fromId,
        uint64 toId,
        uint64 count,
        uint64 timestamp,
        address submitter
    );

    struct Anchor {
        bytes32 root;
        uint64  fromId;
        uint64  toId;
        uint64  count;
        uint64  timestamp;
        address submitter;
    }

    Anchor[] private _anchors;

    address public immutable platform;

    modifier onlyPlatform() {
        require(msg.sender == platform, "CareOS: caller is not platform");
        _;
    }

    constructor(address _platform) {
        require(_platform != address(0), "CareOS: zero platform address");
        platform = _platform;
    }

    /// Publish a new audit-chain anchor. Monotonic: toId must advance.
    function anchor(
        bytes32 root,
        uint64 fromId,
        uint64 toId,
        uint64 count
    ) external onlyPlatform returns (uint256 index) {
        require(root != bytes32(0), "CareOS: empty root");
        require(toId >= fromId, "CareOS: bad range");
        if (_anchors.length > 0) {
            require(toId > _anchors[_anchors.length - 1].toId, "CareOS: toId not advancing");
        }

        _anchors.push(Anchor({
            root:       root,
            fromId:     fromId,
            toId:       toId,
            count:      count,
            timestamp:  uint64(block.timestamp),
            submitter:  msg.sender
        }));

        index = _anchors.length - 1;
        emit AuditAnchored(index, root, fromId, toId, count, uint64(block.timestamp), msg.sender);
    }

    // ── Views ───────────────────────────────────────────────────────────────

    function anchorCount() external view returns (uint256) {
        return _anchors.length;
    }

    function getAnchor(uint256 index) external view returns (Anchor memory) {
        require(index < _anchors.length, "CareOS: index out of range");
        return _anchors[index];
    }

    function latest() external view returns (
        bytes32 root,
        uint64 fromId,
        uint64 toId,
        uint64 count,
        uint64 timestamp
    ) {
        require(_anchors.length > 0, "CareOS: no anchors yet");
        Anchor storage a = _anchors[_anchors.length - 1];
        return (a.root, a.fromId, a.toId, a.count, a.timestamp);
    }

    /// True iff the given root has ever been anchored on-chain.
    function isAnchored(bytes32 root) external view returns (bool) {
        for (uint256 i = _anchors.length; i > 0; i--) {
            if (_anchors[i - 1].root == root) {
                return true;
            }
        }
        return false;
    }
}
