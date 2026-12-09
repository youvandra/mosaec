# Mosaec

**Borrow USDC against ZEC, BTC or SOL with one fixed repayment, one fixed date and no liquidation.**
A pawn shop for native coins on NEAR: your coins wait in a sealed account until you pay.

[Live app](https://mosaec.finance/app) · [Site](https://mosaec.finance) · [Registry on NearBlocks](https://testnet.nearblocks.io/address/v0.mosaec.testnet) · [House Desk ledger](https://mosaec.finance/app/desk) · Tracks: `defi`, `nfts`, `business`

![Borrow screen: lock 1 ZEC, receive 492 USDC now, repay 528.90 USDC by a fixed date](docs/media/borrow.png)

## Why

A borrower who would have repaid on time can still lose the coins: one sharp price move triggers a
liquidation and the coins are sold at the low. On Rhea, the lending market on NEAR that accepts ZEC,
39 accounts lost **3,218 ZEC** in 1,337 liquidations between 27 Oct 2025 and 27 Oct 2026. Those coins
sold for $951k; on 10 Nov 2026 they were worth $3.31M.

A pawn settles on one payment and one date, so a price move alone takes nothing. Over every 90-day window of ZEC history from 2017 to 2026 at 50% loan to value, a liquidating loan
lost the coins in **34.6%** of windows; a pawn lost them in **10.7%**. The numbers
live in [`facts.ts`](<apps/web/app/(site)/_content/facts.ts>) and on [/rates](https://mosaec.finance/rates);
[`scripts/replay`](scripts/replay) recomputes them from the hourly prices committed beside it.

## How It Works

1. **Seal.** You mint a **pack**, a NEAR account with no keys, and move coins into it. The coins sit
   inside the NEAR Intents verifier, held by the pack. NEAR Intents has no testnet, so on testnet
   the verifier is `intents.mosaec.testnet`, running the exact bytes of mainnet `intents.near`
   v0.4.5 (same code hash, first check below).
2. **Split.** You offer the pack. A lender fills it: they pay you USDC and receive the **Title**
   NFT (owns the pack). You keep the **Ticket** NFT: the right to take the coins back by paying a
   fixed amount `K` before a fixed date `T`.
3. **Settle.** Pay `K` by `T` and the coins are yours again. Miss `T` and the lender keeps them.
   The contracts read no price; the only events are a payment and a clock.

```mermaid
stateDiagram-v2
    [*] --> Free: mint + deposit
    Free --> Offered: offer
    Offered --> Free: cancel / Title moves
    Offered --> Written: fill (lender pays, Title to lender, Ticket to borrower)
    Written --> Free: exercise, K paid by T (coins to Ticket holder)
    Written --> Free: expire after T (coins stay with Title holder)
    Written --> Grace: verifier pause or lock recorded in the last 24 h
    Grace --> Free: exercise until T + 24 h, or expire after
```

Simplified: the full machine (a verifier lock also opens Grace; a decided exercise passes through
`Releasing`) is in [`docs/architecture.md`](docs/architecture.md) §4.

Both NFTs are transferable, so a lender can sell a running loan and a borrower can sell the right to
redeem ([What Moves on Transfer](#what-moves-on-transfer)). The **House Desk** is a team-run lender that fills an instant request seconds after the
borrower signs the offer (5 s on pack 7: offer
[`FVVnQxWA…`](https://testnet.nearblocks.io/txns/FVVnQxWAYidU5twcSZ8rkjYnCrJKzUu1dCg4oC2Q7GyG), fill
[`DyM91uFp…`](https://testnet.nearblocks.io/txns/DyM91uFpakCxn4TcWJoQm7M8LznCYfU46DCFRM2cvLoC)), prices from an hourly rate card its model proposes inside hard bounds, and publishes its books.
Full design: [`docs/architecture.md`](docs/architecture.md). Desk: [`docs/desk.md`](docs/desk.md).

### Where Your Coins Sit

Every balance lives inside the NEAR Intents verifier, under the account that owns it.

| Moment             | Coins                                                                    | USDC                                                                         |
| ------------------ | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| After the faucet   | Your balance in the verifier                                             | Your balance in the verifier                                                 |
| Seal               | The pack's balance in the verifier; the pack has no keys                 | Yours                                                                        |
| Offer              | The pack, frozen at the amounts recorded in the offer                    | Yours                                                                        |
| Fill               | The pack; they leave only for `K` paid by `T`, or to the Title after `T` | The lender's principal moves to your balance; Title to lender, Ticket to you |
| Repay `K` by `T`   | Back to the Ticket holder's balance                                      | `K` waits in the pack for the Title holder to withdraw                       |
| Date passes unpaid | Stay in the pack; the Title holder withdraws them                        | The principal stays with the borrower                                        |
| Any refused call   | The verifier refunds the sender in the same transaction chain            | Same                                                                         |

## Verify It Yourself

One command runs every check below that needs no build. It reads NEAR mainnet, NEAR testnet, the live API and
NEAR Intents, signs nothing and needs only `curl`, `jq` and `python3`:

```console
$ git clone https://github.com/youvandra/mosaec.git && cd mosaec && scripts/verify.sh
PASS  mainnet intents.near runs the published v0.4.5 code hash
PASS  the testnet verifier intents.mosaec.testnet runs the same bytes
PASS  pack 0.v0.mosaec.testnet has no access keys
PASS  a payment one unit short of K is refunded (pack 0)
PASS  the lender cannot take the coins before the date (pack 1)
PASS  the lender sold the Title of pack 16 while the loan ran
PASS  the old Ticket holder then pays K and the pack refunds it (pack 16)
PASS  a solver quotes 0.5 ZEC to USDC inside mainnet intents.near (dry, nothing is sold)
...
ALL CHECKS PASSED (20/20), 1 skipped
```

<details>
<summary>Full output from a fresh clone, 14 Nov 2026 15:53 UTC (14 s)</summary>

```console
== The verifier
PASS  mainnet intents.near runs the published v0.4.5 code hash
      BtA1BEFNS619KkvXFsgcpQ21Tb5yMm32aaUkn7xNothk
PASS  the testnet verifier intents.mosaec.testnet runs the same bytes
      BtA1BEFNS619KkvXFsgcpQ21Tb5yMm32aaUkn7xNothk
== The pack
PASS  pack 0.v0.mosaec.testnet has no access keys
      []
PASS  pack 0.v0.mosaec.testnet runs the one published pack code hash
      4NVfLnVFYQxUPfsHRGpU6h8eKmp2AbQxNR2mYNx3Bwzc
PASS  the registry pins that same pack code hash
      4NVfLnVFYQxUPfsHRGpU6h8eKmp2AbQxNR2mYNx3Bwzc
PASS  the deployed pack code names this repository as its source (NEP-330)
      git+https://github.com/youvandra/mosaec
SKIP  pack code cannot add a key, deploy code or delete itself
      build the contracts first (README, Run Locally), then run this script again
== A loan settles on a payment and a clock
PASS  a payment one unit short of K is refunded (pack 0)
      mt_transfer refused mt_transfer
PASS  the full K returns the coins to the borrower (pack 0)
      mt_transfer exercise_decided mt_transfer contents_released nft_burn
PASS  the lender cannot take the coins before the date (pack 1)
      Smart contract panicked: E_STATE: pack state refuses this call
PASS  after the date the loan expires with no price read (pack 1)
      encumbrance_synced nft_burn expired
PASS  the lender then withdraws the kept coins (pack 1)
      mt_transfer withdrawn
== Both halves of a running loan change hands
PASS  the borrower sold the Ticket of pack 16 while the loan ran
      k16.1 kenkulus.testnet -> filoooc.testnet
PASS  the lender sold the Title of pack 16 while the loan ran
      t16 helpmosaec.testnet -> balabalabuna.testnet
PASS  the old Ticket holder then pays K and the pack refunds it (pack 16)
      E_HOLDER kenkulus.testnet refund 122400000
== The replay
PASS  a 90-day pawn at 50% forfeits in 10.7% of ZEC windows, a liquidating loan in 34.6%
      90d 50% 84262 10.7% 34.6%
== The House Desk
PASS  the desk policy caps every loan at 50% loan to value
      5000
PASS  the desk publishes its book
      fills = repaid + forfeited + running
      now: {"fills":11,"repaid":10,"forfeited":1,"running":0}
PASS  a 900 USDC ask against 0.5 ZEC is cut to the cap
      ltvBps at or below 5000
      now: {"principal":"219000000","repayment":"225030000","ltvBps":4984}
PASS  outside agents get read and prepare tools, never a spend tool
      desk_policy list_offers prepare_fill quote_offer
== NEAR Intents on mainnet
PASS  a solver quotes 0.5 ZEC to USDC inside mainnet intents.near (dry, nothing is sold)
      dry quote returned
      now: 0.5 ZEC -> 439.753467 USDC

ALL CHECKS PASSED (20/20), 1 skipped
```

Lines marked `now:` read live state and change with every loan and every quote.

</details>

Each `PASS` prints the value it read. The skipped check inspects the pack wasm and runs once the
contracts are built ([Run Locally](#run-locally)). The same checks one by one, with no wallet:

| Claim                                                                                                                    | Check                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Expected                                                                                                                                                                                                                                      |
| ------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The testnet verifier runs **the same bytes as mainnet `intents.near`**                                                   | `curl -s https://rpc.mainnet.near.org -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"query","params":{"request_type":"view_account","finality":"final","account_id":"intents.near"}}' \| jq -r .result.code_hash; curl -s https://test.rpc.fastnear.com -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"query","params":{"request_type":"view_account","finality":"final","account_id":"intents.mosaec.testnet"}}' \| jq -r .result.code_hash` | `BtA1BEFNS619KkvXFsgcpQ21Tb5yMm32aaUkn7xNothk` twice: mainnet `intents.near` v0.4.5 (commit `16d04f6`) and our testnet deploy. The same bytes are in [`contracts/res/intents-0.4.5.wasm`](contracts/res), which the sandbox flows run against |
| Packs hold coins with **no access keys**                                                                                 | `curl -s https://test.rpc.fastnear.com -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"query","params":{"request_type":"view_access_key_list","finality":"final","account_id":"0.v0.mosaec.testnet"}}' \| jq -c .result.keys`                                                                                                                                                                                                                                             | `[]`                                                                                                                                                                                                                                          |
| Pack code **cannot add a key, deploy code or delete itself**                                                             | build the contracts (see Run Locally), then `python3 -I scripts/check-wasm-imports.py pack=contracts/target/near/mosaec_pack/mosaec_pack.wasm`                                                                                                                                                                                                                                                                                                                                                      | `pack: 20 imports, batch actions: none`                                                                                                                                                                                                       |
| Every pack runs **one published code hash**                                                                              | `curl -s https://test.rpc.fastnear.com -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"query","params":{"request_type":"view_account","finality":"final","account_id":"0.v0.mosaec.testnet"}}' \| jq -r .result.global_contract_hash`                                                                                                                                                                                                                                     | `4NVfLnVFYQxUPfsHRGpU6h8eKmp2AbQxNR2mYNx3Bwzc`, the `pack_code_hash` in the registry's `config` view                                                                                                                                          |
| Deployed pack code was **built from this repo**                                                                          | `curl -s https://test.rpc.fastnear.com -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"query","params":{"request_type":"call_function","finality":"final","account_id":"0.v0.mosaec.testnet","method_name":"contract_source_metadata","args_base64":"e30="}}' \| jq -r '.result.result \| implode \| fromjson.build_info.source_code_snapshot'`                                                                                                                           | `git+https://github.com/youvandra/mosaec?rev=c4e55ef…` (NEP-330; CI builds it in the pinned `sourcescan/cargo-near` image, so a local macOS build hashes differently)                                                                         |
| A short payment is **refunded**; the full `K` returns the coins                                                          | testnet txs [`DA6efUeU…`](https://testnet.nearblocks.io/txns/DA6efUeUQLRbLaCYkFU4N1j96XvqGEHR2UKwVuiKnwr5) (K minus 1 unit) and [`FWbhwnW2…`](https://testnet.nearblocks.io/txns/FWbhwnW2LLQy45QfD3gzfXRGsisQ5R249ZeYVi72jPVZ) (K) on pack 0                                                                                                                                                                                                                                                        | first refunded, pack stays written; second sends 0.5 ZEC back to the borrower                                                                                                                                                                 |
| A missed date **keeps the coins** with the lender, no price involved                                                     | early expire [`BKgwJo7i…`](https://testnet.nearblocks.io/txns/BKgwJo7i3mKc6BgdUGwevZeER1Ud7Qy8twaeMiX7ymc9), expire after T [`2ETfJRTc…`](https://testnet.nearblocks.io/txns/2ETfJRTc6a2buLKQ8i7qapr1x1KGnETYBEtf5ehr2xwK) on pack 1                                                                                                                                                                                                                                                                | `E_STATE` before T; after T the lender holds the Title and withdraws 0.5 ZEC in [`cc8UhHaw…`](https://testnet.nearblocks.io/txns/cc8UhHawphno44JNmwWdwyVkk4w81vvR7oCtYQnbwoo)                                                                 |
| A 90-day pawn at 50% **forfeits in 10.7%** of ZEC windows; a liquidating loan in 34.6%                                   | `python3 -I scripts/replay/rolling_replay.py` (Python 3.11+, standard library, about a second)                                                                                                                                                                                                                                                                                                                                                                                                      | the line marked `*`: `90d  50%  84262  10.7%  34.6%`                                                                                                                                                                                          |
| At 90 days and 50%, the desk **loses principal in 8.3%** of ZEC windows and keeps 0.90x of the loan in ZEC at the median | `python3 -I scripts/replay/desk_replay.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                          | the line marked `*`: `90d  50%  84262  10.5%  8.3%  0.90x  0.45x  6.15%`                                                                                                                                                                      |
| The desk **quotes at most 50% loan to value**; a fill honours the quoted terms                                           | `curl -s 'https://mosaec.finance/api/desk/quote?asset=ZEC&amount=50000000&term=2592000000000000&principal=900000000' \| jq .quote.ltvBps`                                                                                                                                                                                                                                                                                                                                                           | a number at or below `5000` (the 900 USDC ask is cut to what 0.5 ZEC supports)                                                                                                                                                                |
| The desk's books are **public**                                                                                          | `curl -s https://mosaec.finance/api/desk/ledger \| jq '{state: .status.state, usdc: .treasury.usdc, book: (.book \| {fills, repaid, forfeited})}'`                                                                                                                                                                                                                                                                                                                                                  | live state, treasury in USDC base units, fills and outcomes                                                                                                                                                                                   |
| Kept coins are marked at a **NEAR Intents quote, never executed**                                                        | after `pnpm install`: `pnpm --filter @mosaec/desk exec vitest run src/intents.test.ts`                                                                                                                                                                                                                                                                                                                                                                                                              | 4 tests pass against a recorded 1Click `dry: true` response                                                                                                                                                                                   |
| A solver **quotes the collateral inside mainnet `intents.near`** today                                                   | `scripts/verify.sh`, last check: a live 1Click `dry: true` quote for 0.5 ZEC to USDC                                                                                                                                                                                                                                                                                                                                                                                                                | `dry quote returned` and the USDC amount; nothing is sold                                                                                                                                                                                     |
| Outside agents can **read and prepare**, never spend                                                                     | `curl -s -X POST https://mosaec.finance/mcp -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \| grep -o '"name":"[a-z_]*"'`                                                                                                                                                                                                                                                                                 | `desk_policy`, `list_offers`, `quote_offer`, `prepare_fill`                                                                                                                                                                                   |

NearBlocks turns away scripted clients. The transactions above read the same from archival RPC,
with the events each one emitted:

```console
$ tx() { curl -s https://archival-rpc.testnet.fastnear.com -H 'content-type: application/json' -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tx\",\"params\":{\"tx_hash\":\"$1\",\"sender_account_id\":\"$2\",\"wait_until\":\"FINAL\"}}" | jq -r '.result | .status.Failure.ActionError.kind.FunctionCallError.ExecutionError // ([.receipts_outcome[].outcome.logs[] | select(startswith("EVENT_JSON:")) | ltrimstr("EVENT_JSON:") | fromjson | .event] | join(" "))'; }
$ tx DA6efUeUQLRbLaCYkFU4N1j96XvqGEHR2UKwVuiKnwr5 borrower.mosaec.testnet
mt_transfer refused mt_transfer
$ tx FWbhwnW2LLQy45QfD3gzfXRGsisQ5R249ZeYVi72jPVZ borrower.mosaec.testnet
mt_transfer exercise_decided mt_transfer contents_released nft_burn
$ tx BKgwJo7i3mKc6BgdUGwevZeER1Ud7Qy8twaeMiX7ymc9 lender.mosaec.testnet
Smart contract panicked: E_STATE: pack state refuses this call
$ tx 2ETfJRTc6a2buLKQ8i7qapr1x1KGnETYBEtf5ehr2xwK lender.mosaec.testnet
encumbrance_synced nft_burn expired
$ tx cc8UhHawphno44JNmwWdwyVkk4w81vvR7oCtYQnbwoo lender.mosaec.testnet
mt_transfer withdrawn
```

Every pack in the app has a **Verify** page that re-runs the pack checks from your browser against
public RPC: [mosaec.finance/app/verify](https://mosaec.finance/app/verify).

## Check by Track

| Track                  | What the track asks for                    | Where Mosaec shows it                                                                                                                                                          |
| ---------------------- | ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| NFTs That Do Something | NFTs as accounts                           | Each Title and Ticket points at one pack, a keyless sub-account `N.v0.mosaec.testnet` on one global contract. `scripts/verify.sh`, section "The pack"                          |
|                        | How control passes on transfer             | [What Moves on Transfer](#what-moves-on-transfer): the rule, six sale cases with test names, both pack 16 sales on testnet. `scripts/verify.sh`, section "Both halves"         |
|                        | A sale in the middle of a payment          | `cd contracts && cargo test -p mosaec-registry -- sale_mid_fill_refused ticket_transfer_refused_during_exercise`                                                               |
|                        | History per NFT                            | [Pack 16 page](https://mosaec.finance/app/packs/16.v0.mosaec.testnet): every event, every Title and Ticket holder                                                              |
|                        | Every way a seller could keep the money    | [`docs/architecture.md`](docs/architecture.md) §7, one row per threat with its test                                                                                            |
| Unstoppable DeFi       | Lending that settles through NEAR Intents  | Coins and USDC move only as `mt_transfer_call` inside the verifier. `scripts/verify.sh`, section "The verifier"                                                                |
|                        | Show where funds sit at every step         | [Where Your Coins Sit](#where-your-coins-sit)                                                                                                                                  |
|                        | Try it with no funds                       | [No wallet](#try-it-in-two-minutes) below, the desk quote `curl` in the table above, and the mainnet 1Click `dry: true` quote in `scripts/verify.sh`                           |
|                        | Show refunds                               | Pack 0: a payment one unit short of `K` is refunded; pack 16: the old Ticket holder's `K` is refunded with `E_HOLDER`                                                          |
| Autonomous Business    | An agent working inside limits a human set | [`docs/desk.md`](docs/desk.md): the model proposes rates inside hard bounds, the policy re-runs before every signature, kill switch `pnpm --filter @mosaec/desk control pause` |
|                        | A public ledger of every sale and payout   | [/app/desk](https://mosaec.finance/app/desk) and `curl -s https://mosaec.finance/api/desk/ledger`                                                                              |
|                        | Other agents as customers                  | MCP at `https://mosaec.finance/mcp`: `desk_policy`, `list_offers`, `quote_offer`, `prepare_fill`                                                                               |

## Try It in Two Minutes

No wallet, four pages:
[Borrow](https://mosaec.finance/app/borrow) prices a pawn before any signature,
[House Desk](https://mosaec.finance/app/desk) shows the book and every event with its transaction,
[Pack 16](https://mosaec.finance/app/packs/16.v0.mosaec.testnet) shows a loan whose Title and Ticket both changed hands, and
[Verify](https://mosaec.finance/app/verify) re-runs the pack checks from your browser.

With a NEAR testnet wallet:

1. Open [mosaec.finance/app/faucet](https://mosaec.finance/app/faucet), connect a NEAR testnet wallet and claim test ZEC, BTC, SOL and USDC.
2. Go to **Borrow**, pick a coin and a term (15 minutes works for a quick run), choose **Instant**.
3. Sign three times: create the pack, seal the coins, sign the offer. The House Desk fills it and USDC lands in your Mosaec balance.
4. Open **Positions** to repay before the date, or let it pass and watch the desk collect the coins on its ledger.

## What Moves on Transfer

A pack has no keys. The registry reads the current owner of the Title or Ticket at the moment of
every call, so control moves with the NFT and the seller is left with nothing to revoke.

| Sale                           | Buyer gets                                      | Seller is stopped by                                                         | Test                                                                  |
| ------------------------------ | ----------------------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Title of a free pack           | The pack and its coins                          | `withdraw` checks the current Title owner (`E_HOLDER`)                       | `withdraw_rules`                                                      |
| Title while an offer is open   | The pack; the offer closes in the same receipt  | A lender's USDC can never reach the old owner                                | `title_transfer_cancels_offer`                                        |
| Title while a loan runs        | `K` if the borrower repays, the coins after `T` | The Ticket and the principal payout stay with the borrower; withdraw refused | `sold_title_keeps_the_ticket_and_the_payout`                          |
| Ticket while a loan runs       | The right to pay `K` and take the coins         | The holder is read at `begin_exercise`, so the seller's payment is refunded  | `sold_ticket_cannot_exercise`, `ticket_sold_moves_the_exercise_right` |
| Any NFT mid fill or exercise   | Nothing yet: the token is `Pending`             | The transfer returns `E_PENDING` until the payment settles                   | `sale_mid_fill_refused`, `ticket_transfer_refused_during_exercise`    |
| Any NFT by `nft_transfer_call` | The token once `nft_resolve_transfer` settles   | Exercise, withdraw and offer wait for the resolve step                       | `exercise_refused_during_nft_transfer_call`                           |

Both sales have happened on testnet, on pack 16 while its loan ran. The borrower sold the Ticket in
[`DbFSp7nB…`](https://testnet.nearblocks.io/txns/DbFSp7nBVQSomh2vpNPeGVLwogjESpWNuoG5xz2pFv75) and the
lender sold the Title in
[`3DNFHfgt…`](https://testnet.nearblocks.io/txns/3DNFHfgt6M4TkDdPWENcNtKsU1qvZumNVs3KDxBvri3N).
After selling the Ticket, the borrower sent the full `K` to the pack in
[`2o8jKZee…`](https://testnet.nearblocks.io/txns/2o8jKZeePzRZ83gZztp5qLKKuRdN95ak3gdrLEVTfxi2): the
pack answered `E_HOLDER` and the verifier refunded all 122.40 USDC.
`scripts/verify.sh` reads all three transactions from archival RPC, and the
[pack page](https://mosaec.finance/app/packs/16.v0.mosaec.testnet) lists them in its history.

### Check Before You Buy

Before buying a Title or Ticket, open its pack on [Verify](https://mosaec.finance/app/verify): zero
access keys, the published code hash, the coins at the verifier and no verifier lock, read from
public RPC. Each pack page lists every event in its life, including who held the Title and the
Ticket. The full threat model is [`docs/architecture.md`](docs/architecture.md) §7.

## Run Locally

Prerequisites: Node 22 or later, pnpm 10 (`corepack enable`), rustup (toolchain pinned in
`contracts/rust-toolchain.toml`), [cargo-near](https://github.com/near/cargo-near) 0.22+.

```console
$ git clone --recurse-submodules https://github.com/youvandra/mosaec.git && cd mosaec
$ pnpm install                               # also points git hooks at .githooks
$ pnpm test
 Tasks:    7 successful, 7 total            # 317 TypeScript tests

$ cd contracts && cargo test --workspace
test result: ok. 34 passed   (pack)
test result: ok. 50 passed   (registry)
test result: ok. 23 passed   (shared)
test result: ok. 9 passed    (deploy tool)

$ (cd pack && cargo near build non-reproducible-wasm) && (cd registry && cargo near build non-reproducible-wasm)
$ cargo test -p mosaec-tests --features sandbox -- --test-threads 4
test result: ok. 11 passed   # full pawn flows on a local sandbox running the mainnet intents.near v0.4.5 bytes
test result: ok. 2 passed
```

Run the web app against the live testnet API, no database needed:

```console
$ MOSAEC_API_URL=https://mosaec.finance/api pnpm --filter @mosaec/web dev
# open http://localhost:3000
```

The API, indexer and desk also need Postgres and server secrets; each service validates its own env at
boot (`apps/*/src/env.ts`) and names any missing value. Off-chain roles: [`docs/architecture.md`](docs/architecture.md) §10.

## Codemap

| Path                 | What lives there                                                   | Open first            |
| -------------------- | ------------------------------------------------------------------ | --------------------- |
| `contracts/registry` | Title and Ticket NFTs (NEP-171), offers, fills, exercise, expire   | `src/lib.rs`          |
| `contracts/pack`     | The keyless account's code; enforces its own encumbrance           | `src/phase.rs`        |
| `contracts/shared`   | Constants, error codes, events (NEP-297), terms                    | `src/constants.rs`    |
| `contracts/tests`    | Sandbox flows against the real verifier bytes                      | `tests/flows.rs`      |
| `contracts/deploy`   | `mosaec-deploy`: builds a network from an empty root               | `src/plan.rs`         |
| `packages/sdk`       | Typed calls and views for the contracts                            | `src/actions.ts`      |
| `apps/indexer`       | Reads registry and pack transactions into Postgres                 | `src/indexer.ts`      |
| `apps/api`           | Hono API: packs, positions, offers, desk, faucet                   | `src/routes/index.ts` |
| `apps/desk`          | House Desk: policy, rate card, instant quotes, collect, MCP server | `src/desk-service.ts` |
| `apps/web`           | Next.js site and app                                               | `app/app/borrow`      |

## Invariants and Trust

What cannot happen, enforced in code ([`docs/architecture.md`](docs/architecture.md) §6 invariants,
§7 threat table with test names, §8 trust model):

- Coins leave a written pack only to the Ticket holder who paid `K`, or to the Title holder after `T`.
- A pack never gets an access key or new code, for life.
- A refunded payment means no value left the pack or the registry in that chain.
- A pause stops new activity only; it changes the outcome of no existing loan.
- No contract reads a price.

What you trust today:

- **Testnet.** Every coin is a test token. NEAR Intents has no testnet, so the testnet verifier is our deploy of the mainnet `intents.near` v0.4.5 bytes: the code hash matches mainnet (first check above), so every pack, fill and repayment runs through the same verifier logic it meets on mainnet.
- **The testnet verifier key.** `intents.mosaec.testnet` keeps its deployer key. On mainnet Mosaec runs on `intents.near` itself and holds no verifier key.
- **The registry key.** `v0.mosaec.testnet` keeps its deployer key during the hackathon so defects can be fixed. The mainnet plan removes it after the first full cycle.
- **The guardian** (`mosaec.testnet`) can pause new activity only; open loans run to term.
- **The House Desk** is run by the team. Its key is full-access because fills are `mt_transfer_call` with 1 yoctoNEAR, which function-call keys cannot attach; the account holds only the desk budget.
- **Bridge custody** on mainnet: verifier balances are claims on bridged assets.

## NEAR Pieces

| Piece                           | Job here                                                                    | Code                                                                                                                               |
| ------------------------------- | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| NEAR Intents verifier (NEP-245) | Holds every pack's coins; fills and repayments arrive as `mt_transfer_call` | `mt_on_transfer` in `contracts/registry/src/lib.rs` and `contracts/pack/src/lib.rs`; outbound calls in `contracts/pack/src/ext.rs` |
| Global contracts                | One pack code hash shared by every pack account                             | `contracts/registry/src/calls.rs`                                                                                                  |
| Keyless accounts                | The pack is an account nobody can sign for                                  | `scripts/check-wasm-imports.py`                                                                                                    |
| NEP-171 NFTs                    | Title and Ticket, transferable rights over one pack                         | `contracts/registry/src/nft.rs`, public methods in `contracts/registry/src/lib.rs`                                                 |
| 1Click (`dry: true`)            | Marks coins the desk keeps at a real solver quote                           | `apps/desk/src/intents.ts`                                                                                                         |

## What Is Real Today

| Piece                         | Status                                                                                                                                                  |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Contracts and every loan      | Live on NEAR testnet; every transaction above is public                                                                                                 |
| The verifier                  | The mainnet `intents.near` v0.4.5 bytes, deployed by us on testnet because NEAR Intents has no testnet; same code hash, checked first above             |
| Coins and USDC                | Test tokens from the [faucet](https://mosaec.finance/app/faucet)                                                                                        |
| Mainnet                       | `intents.near` and a 1Click `dry: true` quote are read live; no pawn has run on mainnet yet                                                             |
| Lenders                       | The House Desk (11 loans so far) and wallets the team runs (packs 16 and 22). Nine offers are open on testnet; any wallet with faucet USDC can fill one |
| Kept coins on the desk ledger | Marked at the 1Click quote taken when the desk kept them; nothing is sold                                                                               |

Unaudited. Home-chain withdrawals are closed until bridge minimums are measured. Retries such as
`claim_payout` and `finalize_exercise` are open to anyone, and a keeper that sends them
automatically is mainnet work.

## Prior Art

| Work                  | Difference                                                                                                                |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Rhea, Templar, Kamino | Pooled lending with oracle liquidation; Mosaec has a fixed date, no oracle and no liquidation                             |
| Timeswap, Ajna        | Oracle-free lending on EVM; Mosaec keeps native assets with home-chain exit and makes the redemption right a liquid NFT   |
| NFT lending venues    | Fixed-term loans against NFTs in escrow; here the collateral is fungible native coins and the borrower's side is tradable |
| Pawnbroking, repo     | Sale with a right to redeem by a date; here that right is an NFT and the collateral is visible on chain                   |

## Disclosures

- AI use: Claude Code assisted with code, tests and docs. The mechanism, contracts design, trust model and every deploy were reviewed and run by the team, with each change gated by CI.
- Baseline: Mosaec's own code was written during the hackathon; the first commit is dated 11 Nov 2026.
  Third-party code: [`near/intents`](https://github.com/near/intents) as the `vendor/intents` submodule and
  its v0.4.5 build in `contracts/res`.
- Libraries: near-sdk, cargo-near, near-workspaces and near-sandbox for the contracts and their tests;
  near-api-js, `@near-js/*` and NEAR Wallet Selector (Meteor, HOT, Intear, MyNearWallet) for chain access;
  Next.js and React for the web app; Hono for the API; Drizzle ORM with postgres.js; Zod; the Model Context
  Protocol SDK for the desk's MCP server; Vitest; Phosphor icons; Geist; Sentry. Versions are pinned in each
  `package.json`, `pnpm-lock.yaml` and `contracts/Cargo.lock`.
- Model: the House Desk agent calls a model served on the desk's own host behind an OpenAI-compatible
  endpoint ([`docs/desk.md`](docs/desk.md)).
- Template: the site's layout, type scale, colour and motion follow the "Saro" Framer template by Viyako
  Designs, used under its licence. Photos and logos and their sources are listed in
  [`apps/web/ASSETS.md`](apps/web/ASSETS.md).
- License: MIT, see [LICENSE](LICENSE).
