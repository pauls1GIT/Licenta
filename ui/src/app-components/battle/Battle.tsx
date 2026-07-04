import { useBattleStore } from "@/stores/battleStore";
import BattleEntry from "./BattleEntry";
import BattleLobby from "./BattleLobby";
import BattleGame from "./BattleGame";
import BattleGameOver from "./BattleGameOver";

export default function Battle() {
  const phase = useBattleStore((s) => s.phase);

  if (phase === "lobby") return <BattleLobby />;
  if (phase === "game") return <BattleGame />;
  if (phase === "gameover") return <BattleGameOver />;
  return <BattleEntry />;
}
