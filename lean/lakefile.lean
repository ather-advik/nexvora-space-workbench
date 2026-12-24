import Lake
open Lake DSL

package nexvoraFormal

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @ "v4.37.1"

@[default_target]
lean_lib NexvoraFormal
