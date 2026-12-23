// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

// Simulation only: a token models a USD 1 claim on one invoice. It does not
// transfer legal title or prove that an off-chain debtor or custodian will pay.
contract MockCash is ERC20 {
    constructor() ERC20("Simulated USD", "sUSD") {}
    function decimals() public pure override returns(uint8) { return 0; }
    function faucet(address to,uint256 amount) external { _mint(to,amount); }
}

contract InvoiceClaim is ERC20, ReentrancyGuard {
    using SafeERC20 for ERC20;
    address public immutable issuer;
    address public immutable approver;
    address public immutable agent;
    ERC20 public immutable cash;
    uint256 public immutable faceValue;
    uint256 public immutable mandateExpiry;
    uint256 public constant MAX_ACTION=5000;
    uint256 public backing;
    uint256 public observedAt;
    uint256 public totalRedeemed;
    bytes32 public evidenceHash;
    mapping(address=>bool) public eligible;
    mapping(bytes32=>bool) public approved;
    mapping(bytes32=>bool) public usedRequest;
    event Attested(uint256 backing,uint256 observedAt,bytes32 evidenceHash);
    event Approved(bytes32 intent,bytes32 requestId);
    event Executed(uint8 kind,address holder,uint256 amount,bytes32 requestId);
    constructor(address issuer_,address approver_,address agent_,address cash_,uint256 face_)
        ERC20("Simulated Invoice Claim","INV") {
        require(issuer_!=approver_ && issuer_!=agent_ && approver_!=agent_,"roles must differ");
        issuer=issuer_; approver=approver_; agent=agent_; cash=ERC20(cash_);
        faceValue=face_; mandateExpiry=block.timestamp+7 days;
    }
    function decimals() public pure override returns(uint8) { return 0; }
    function setEligible(address who,bool yes) external {
        require(msg.sender==issuer,"issuer only"); eligible[who]=yes;
    }
    function attest(uint256 amount,uint256 at,bytes32 evidence) external {
        require(msg.sender==issuer,"issuer only");
        require(at<=block.timestamp && amount<=faceValue-totalRedeemed,"invalid attestation");
        require(amount>=totalSupply(),"backing below outstanding claims");
        backing=amount; observedAt=at; evidenceHash=evidence;
        emit Attested(amount,at,evidence);
    }
    function intentHash(uint8 kind,address holder,uint256 amount,bytes32 id,uint256 deadline) public view returns(bytes32) {
        return keccak256(abi.encode(block.chainid,address(this),kind,holder,amount,id,deadline,evidenceHash));
    }
    function valid(uint8 kind,address holder,uint256 amount,bytes32 id,uint256 deadline) internal view {
        require(kind==1 || kind==2,"bad action");
        require(eligible[holder],"ineligible holder");
        require(amount>0 && amount<=MAX_ACTION,"mandate limit");
        require(block.timestamp<=deadline && deadline<=mandateExpiry,"expired mandate or intent");
        require(observedAt>0 && block.timestamp<=observedAt+1 days,"stale backing");
        require(!usedRequest[id],"duplicate request");
    }
    function approveAction(uint8 kind,address holder,uint256 amount,bytes32 id,uint256 deadline) external {
        require(msg.sender==approver,"approver only"); valid(kind,holder,amount,id,deadline);
        bytes32 h=intentHash(kind,holder,amount,id,deadline); approved[h]=true;
        emit Approved(h,id);
    }
    function execute(uint8 kind,address holder,uint256 amount,bytes32 id,uint256 deadline) external nonReentrant {
        require(msg.sender==agent,"agent only"); valid(kind,holder,amount,id,deadline);
        bytes32 h=intentHash(kind,holder,amount,id,deadline); require(approved[h],"approval missing");
        usedRequest[id]=true; approved[h]=false;
        if(kind==1) {
            require(totalSupply()+amount<=backing,"insufficient backing");
            cash.safeTransferFrom(holder,issuer,amount); _mint(holder,amount);
        } else {
            require(cash.balanceOf(address(this))>=amount,"insufficient cash");
            _spendAllowance(holder,agent,amount);
            _burn(holder,amount); totalRedeemed+=amount; backing-=amount;
            cash.safeTransfer(holder,amount);
        }
        emit Executed(kind,holder,amount,id);
    }
    function fund(uint256 amount) external nonReentrant {
        require(msg.sender==issuer,"issuer only"); cash.safeTransferFrom(issuer,address(this),amount);
    }
    function _update(address from,address to,uint256 value) internal override {
        if(from!=address(0)) require(eligible[from],"ineligible sender");
        if(to!=address(0)) require(eligible[to],"ineligible receiver");
        super._update(from,to,value);
    }
}
