#include "GlistCoopGameMode.h"
void AGlistCoopGameMode::PreLogin(const FString& Options,const FString& Address,const FUniqueNetIdRepl& UniqueId,FString& ErrorMessage)
{
    Super::PreLogin(Options,Address,UniqueId,ErrorMessage);
    if (ErrorMessage.IsEmpty() && GetNumPlayers()>=5) ErrorMessage=TEXT("Glist Prison supports a maximum of five players including the host.");
}
