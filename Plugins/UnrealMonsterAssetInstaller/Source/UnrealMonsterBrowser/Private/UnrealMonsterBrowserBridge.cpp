#include "UnrealMonsterBrowserBridge.h"

#include "Modules/ModuleManager.h"
#include "UnrealMonsterBrowserModule.h"

void UUnrealMonsterBrowserBridge::Install(const FString& InstallUrl)
{
    if (FUnrealMonsterBrowserModule* Module = FModuleManager::GetModulePtr<FUnrealMonsterBrowserModule>(TEXT("UnrealMonsterBrowser")))
    {
        Module->TryHandleInstallUrl(InstallUrl);
    }
}
