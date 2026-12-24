# Car sounds

Engine, tyres, skids, door, crash and horn: `sounds.car`.
Format and rules: `docs/sound-contract.md`. How sounds are made and the licence:
`../_template/README.md`. AI-generated with Stable Audio 3. Powered by Stability AI.

The three engine loops are one engine: idle and high start from the take used
for `engine_mid`, played slower or faster, and the model redraws them. `revs`
gives their speed relative to `engine_mid`, so the game can blend between them
and shift their pitch.
