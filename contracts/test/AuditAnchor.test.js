const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("AuditAnchor", function () {
  let anchor, platform, other;
  const root1 = ethers.keccak256(ethers.toUtf8Bytes("head-1"));
  const root2 = ethers.keccak256(ethers.toUtf8Bytes("head-2"));

  beforeEach(async function () {
    [platform, other] = await ethers.getSigners();
    const Anchor = await ethers.getContractFactory("AuditAnchor");
    anchor = await Anchor.connect(platform).deploy(platform.address);
    await anchor.waitForDeployment();
  });

  it("anchors a root and exposes it via latest()", async function () {
    await anchor.connect(platform).anchor(root1, 1, 36, 36);
    expect(await anchor.anchorCount()).to.equal(1);

    const [root, fromId, toId, count] = await anchor.latest();
    expect(root).to.equal(root1);
    expect(fromId).to.equal(1);
    expect(toId).to.equal(36);
    expect(count).to.equal(36);
    expect(await anchor.isAnchored(root1)).to.equal(true);
    expect(await anchor.isAnchored(root2)).to.equal(false);
  });

  it("requires toId to advance monotonically", async function () {
    await anchor.connect(platform).anchor(root1, 1, 36, 36);
    // Valid range (toId >= fromId) but toId does not advance past the last anchor.
    await expect(
      anchor.connect(platform).anchor(root2, 10, 20, 11)
    ).to.be.revertedWith("CareOS: toId not advancing");
  });

  it("rejects anchor from non-platform", async function () {
    await expect(
      anchor.connect(other).anchor(root1, 1, 36, 36)
    ).to.be.revertedWith("CareOS: caller is not platform");
  });

  it("rejects an empty root", async function () {
    await expect(
      anchor.connect(platform).anchor(ethers.ZeroHash, 1, 36, 36)
    ).to.be.revertedWith("CareOS: empty root");
  });
});
