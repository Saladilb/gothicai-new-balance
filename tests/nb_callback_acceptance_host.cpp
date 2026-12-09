// Test producer only. Compile owned probe with GOTHICAI_NB_HOST_MOCK, not a Union DLL.
#include "union_mock.hpp"
#include <iostream>
#include <string_view>

extern "C" void Game_Init();
extern "C" void Game_LoadBegin_NewGame();
extern "C" void Game_LoadEnd_NewGame();
extern "C" void Game_SaveEnd();
extern "C" void Game_LoadBegin_SaveGame();
extern "C" void Game_LoadEnd_SaveGame();
extern "C" void Game_LoadBegin_ChangeLevel();
extern "C" void Game_LoadEnd_ChangeLevel();
extern "C" void Game_Exit();

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const std::string_view mode(argv[1]);
    if (mode!="first_cycle" && mode!="first_cycle_with_level" && mode!="abort_before_end"
        && mode!="missing_barrier" && mode!="late_callback" && mode!="wrong_engine") return 2;
    if (mode!="wrong_engine") UnionCore::Union.engine = Engine_G2A;
    Game_Init();
    Game_LoadBegin_NewGame();
    Game_LoadEnd_NewGame();
    Game_SaveEnd();
    if (mode!="missing_barrier") Game_LoadBegin_SaveGame();
    if (mode!="abort_before_end") {
        Game_LoadEnd_SaveGame();
        if (mode=="first_cycle_with_level") {
            Game_LoadBegin_ChangeLevel();
            Game_LoadEnd_ChangeLevel();
        }
        Game_Exit();
        if (mode=="late_callback") Game_LoadEnd_SaveGame();
    }
    for (const auto& line:union_mock::lines) std::cout << line;
}
