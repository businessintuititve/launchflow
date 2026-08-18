const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("CareOSEscrow", function () {
  let escrow, usdc, platform, buyer, patient, other;
  const agreementId = 1n;
  const amount = 1_000_000n; // 1 USDC (6 decimals)
  const consentHash = ethers.keccak256(ethers.toUtf8Bytes("consent-1"));
  const bundleHash = ethers.keccak256(ethers.toUtf8Bytes("bundle-1"));

  beforeEach(async function () {
    [platform, buyer, patient, other] = await ethers.getSigners();

    const Mock = await ethers.getContractFactory("MockERC20");
    usdc = await Mock.deploy("USD Coin", "USDC", 6);
    await usdc.waitForDeployment();

    const Escrow = await ethers.getContractFactory("CareOSEscrow");
    escrow = await Escrow.connect(platform).deploy(platform.address);
    await escrow.waitForDeployment();

    await usdc.mint(buyer.address, amount);
    await usdc.connect(buyer).approve(await escrow.getAddress(), amount);
  });

  it("runs the full fund -> consent -> delivery -> release flow", async function () {
    await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash);
    expect(await escrow.statusOf(agreementId)).to.equal(1); // Funded

    await escrow.connect(platform).confirmConsent(agreementId, consentHash);
    expect(await escrow.statusOf(agreementId)).to.equal(2); // ConsentConfirmed

    await escrow.connect(platform).confirmDelivery(agreementId, bundleHash, 42);
    expect(await escrow.statusOf(agreementId)).to.equal(3); // DeliveryConfirmed

    await escrow.connect(platform).release(agreementId);
    expect(await escrow.statusOf(agreementId)).to.equal(4); // Released
    expect(await usdc.balanceOf(patient.address)).to.equal(amount);
  });

  it("rejects confirmConsent when the consent hash does not match", async function () {
    await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash);
    const wrong = ethers.keccak256(ethers.toUtf8Bytes("wrong"));
    await expect(
      escrow.connect(platform).confirmConsent(agreementId, wrong)
    ).to.be.revertedWith("CareOS: consent hash mismatch");
  });

  it("rejects onlyPlatform functions from other accounts", async function () {
    await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash);
    await expect(
      escrow.connect(other).confirmConsent(agreementId, consentHash)
    ).to.be.revertedWith("CareOS: caller is not platform");
  });

  it("refunds the buyer on patient revoke", async function () {
    await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash);
    await escrow.connect(patient).revoke(agreementId);
    expect(await escrow.statusOf(agreementId)).to.equal(6); // Revoked
    expect(await usdc.balanceOf(buyer.address)).to.equal(amount);
  });

  it("blocks release before delivery is confirmed", async function () {
    await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash);
    await escrow.connect(platform).confirmConsent(agreementId, consentHash);
    await expect(
      escrow.connect(platform).release(agreementId)
    ).to.be.revertedWith("CareOS: delivery not confirmed");
  });
});
