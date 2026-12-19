#pragma once

#include "Containers/Ticker.h"
#include "CoreMinimal.h"
#include "Interfaces/IHttpRequest.h"
#include "Modules/ModuleManager.h"

class FSlateStyleSet;
class STextBlock;
class SWebBrowser;
class SWindow;
class UUnrealMonsterBrowserBridge;
struct FWebNavigationRequest;

enum class EUnrealMonsterInstallType : uint8
{
    Content,
    Plugin
};

class FUnrealMonsterBrowserModule final : public IModuleInterface
{
public:
    virtual void StartupModule() override;
    virtual void ShutdownModule() override;
    bool TryHandleInstallUrl(const FString& Url);

private:
    void RegisterStyle();
    void UnregisterStyle();
    void RegisterMenus();
    void OpenBrowserWindow();
    void ReloadBrowser();
    void OpenExternalBrowser() const;
    void HandleBrowserLoadError();
    bool HandleBeforeNavigation(const FString& Url, const FWebNavigationRequest& Request);
    bool HandleBeforePopup(FString Url, FString Target);
    void InjectInstallerJavascript();
    void DownloadAndInstallAsset(const FString& DownloadUrl, EUnrealMonsterInstallType InstallType, const FString& AssetName);
    void InstallDownloadedZip(const FString& ZipPath, EUnrealMonsterInstallType InstallType, const FString& AssetName);
    bool ExtractZipFile(const FString& ZipPath, EUnrealMonsterInstallType InstallType, FString& OutInstalledRoot);
    bool IsSafeArchivePath(const FString& ArchivePath) const;
    bool WriteArchiveFile(const FString& ArchivePath, const TArray<uint8>& Data, EUnrealMonsterInstallType InstallType, FString& OutInstalledRoot) const;
    void RescanInstalledContent(const FString& InstalledRoot) const;
    void ShowMessage(const FText& Title, const FText& Message) const;
    void BeginInstallNotification(const FText& Message);
    void UpdateInstallNotification(const FText& Message, float Progress);
    void FinishInstallNotification(const FText& Message, bool bSucceeded);

    TSharedPtr<FSlateStyleSet> StyleSet;
    TWeakPtr<SWebBrowser> ActiveBrowser;
    TWeakPtr<SWindow> BrowserWindow;
    UUnrealMonsterBrowserBridge* BrowserBridge = nullptr;
    TWeakPtr<SWindow> InstallProgressWindow;
    TSharedPtr<STextBlock> InstallStatusText;
    FHttpRequestPtr ActiveDownloadRequest;
    FTSTicker::FDelegateHandle DeferredLoadTickerHandle;
    FTSTicker::FDelegateHandle CloseProgressTickerHandle;
    bool bShuttingDown = false;
};
