#include "UnrealMonsterBrowserModule.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "Brushes/SlateImageBrush.h"
#include "Containers/Ticker.h"
#include "FileUtilities/ZipArchiveReader.h"
#include "Framework/Application/SlateApplication.h"
#include "GenericPlatform/GenericPlatformHttp.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformProcess.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/FileHelper.h"
#include "Misc/MessageDialog.h"
#include "Misc/Paths.h"
#include "Serialization/Archive.h"
#include "Styling/SlateStyle.h"
#include "Styling/SlateStyleRegistry.h"
#include "ToolMenus.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/SWindow.h"
#include "SWebBrowser.h"
#include "UnrealMonsterBrowserBridge.h"

namespace UnrealMonsterBrowser
{
    static const FName StyleName(TEXT("UnrealMonsterBrowserStyle"));
    static const FName IconName(TEXT("UnrealMonsterBrowser.Icon"));
    static const FString WebsiteUrl(TEXT("https://unrealmonster.com"));
    static const FString InstallScheme(TEXT("unrealmonster://install"));
    static const FString WebInstallMarker(TEXT("um_install=1"));
}

namespace
{
    FString GetQueryValue(const FString& Url, const FString& Key)
    {
        FString Query;
        if (!Url.Split(TEXT("?"), nullptr, &Query))
        {
            return FString();
        }

        TArray<FString> Pairs;
        Query.ParseIntoArray(Pairs, TEXT("&"), true);
        for (const FString& Pair : Pairs)
        {
            FString PairKey;
            FString PairValue;
            if (Pair.Split(TEXT("="), &PairKey, &PairValue) && PairKey.Equals(Key, ESearchCase::IgnoreCase))
            {
                return FGenericPlatformHttp::UrlDecode(PairValue);
            }
        }

        return FString();
    }

    FString GetDownloadExtension(const FString& DownloadUrl)
    {
        FString UrlWithoutQuery = DownloadUrl;
        UrlWithoutQuery.Split(TEXT("?"), &UrlWithoutQuery, nullptr);
        UrlWithoutQuery.Split(TEXT("#"), &UrlWithoutQuery, nullptr);

        FString Extension = FPaths::GetExtension(UrlWithoutQuery, true).ToLower();
        if (Extension.IsEmpty())
        {
            Extension = TEXT(".zip");
        }

        return Extension;
    }
}

void FUnrealMonsterBrowserModule::StartupModule()
{
    bShuttingDown = false;
    RegisterStyle();
    BrowserBridge = NewObject<UUnrealMonsterBrowserBridge>();
    BrowserBridge->AddToRoot();

    UToolMenus::RegisterStartupCallback(
        FSimpleMulticastDelegate::FDelegate::CreateRaw(this, &FUnrealMonsterBrowserModule::RegisterMenus));
}

void FUnrealMonsterBrowserModule::ShutdownModule()
{
    bShuttingDown = true;

    if (DeferredLoadTickerHandle.IsValid())
    {
        FTSTicker::RemoveTicker(DeferredLoadTickerHandle);
        DeferredLoadTickerHandle.Reset();
    }

    if (CloseProgressTickerHandle.IsValid())
    {
        FTSTicker::RemoveTicker(CloseProgressTickerHandle);
        CloseProgressTickerHandle.Reset();
    }

    if (ActiveDownloadRequest.IsValid())
    {
        ActiveDownloadRequest->CancelRequest();
        ActiveDownloadRequest.Reset();
    }

    if (const TSharedPtr<SWebBrowser> Browser = ActiveBrowser.Pin())
    {
        Browser->LoadURL(TEXT("about:blank"));
    }
    ActiveBrowser.Reset();
    InstallStatusText.Reset();

    if (const TSharedPtr<SWindow> ProgressWindow = InstallProgressWindow.Pin())
    {
        ProgressWindow->RequestDestroyWindow();
    }
    InstallProgressWindow.Reset();

    if (const TSharedPtr<SWindow> Window = BrowserWindow.Pin())
    {
        Window->RequestDestroyWindow();
    }
    BrowserWindow.Reset();

    UToolMenus::UnRegisterStartupCallback(this);

    if (UToolMenus::IsToolMenuUIEnabled())
    {
        UToolMenus::UnregisterOwner(this);
    }

    BrowserBridge = nullptr;

    UnregisterStyle();
}

void FUnrealMonsterBrowserModule::RegisterStyle()
{
    TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(TEXT("UnrealMonsterAssetInstaller"));
    if (!Plugin.IsValid())
    {
        Plugin = IPluginManager::Get().FindPlugin(TEXT("UnrealMonsterBrowser"));
    }
    if (!Plugin.IsValid())
    {
        return;
    }

    StyleSet = MakeShared<FSlateStyleSet>(UnrealMonsterBrowser::StyleName);
    StyleSet->SetContentRoot(Plugin->GetBaseDir() / TEXT("Resources"));

    const FVector2D IconSize(40.0f, 40.0f);
    StyleSet->Set(
        UnrealMonsterBrowser::IconName,
        new FSlateImageBrush(StyleSet->RootToContentDir(TEXT("Icon40"), TEXT(".png")), IconSize));

    FSlateStyleRegistry::RegisterSlateStyle(*StyleSet);
}

void FUnrealMonsterBrowserModule::UnregisterStyle()
{
    if (StyleSet.IsValid())
    {
        FSlateStyleRegistry::UnRegisterSlateStyle(*StyleSet);
        StyleSet.Reset();
    }
}

void FUnrealMonsterBrowserModule::RegisterMenus()
{
    FToolMenuOwnerScoped OwnerScoped(this);

    if (UToolMenu* ToolbarMenu = UToolMenus::Get()->ExtendMenu(TEXT("LevelEditor.LevelEditorToolBar.AssetsToolBar")))
    {
        FToolMenuSection& ToolbarSection = ToolbarMenu->FindOrAddSection(TEXT("Content"));
        FToolMenuEntry Entry = FToolMenuEntry::InitToolBarButton(
            TEXT("OpenUnrealMonsterToolbar"),
            FUIAction(FExecuteAction::CreateRaw(this, &FUnrealMonsterBrowserModule::OpenBrowserWindow)),
            FText::FromString(TEXT("Unreal Monster")),
            FText::FromString(TEXT("Open Unreal Monster inside the editor")),
            FSlateIcon(UnrealMonsterBrowser::StyleName, UnrealMonsterBrowser::IconName));
        Entry.InsertPosition = FToolMenuInsert(TEXT("AddContent"), EToolMenuInsertType::Before);
        ToolbarSection.AddEntry(Entry);
    }

    if (UToolMenu* WindowMenu = UToolMenus::Get()->ExtendMenu(TEXT("LevelEditor.MainMenu.Window")))
    {
        FToolMenuSection& WindowSection = WindowMenu->FindOrAddSection(TEXT("WindowLayout"));
        WindowSection.AddMenuEntry(
            TEXT("OpenUnrealMonsterWindow"),
            FText::FromString(TEXT("Unreal Monster")),
            FText::FromString(TEXT("Open Unreal Monster inside the editor")),
            FSlateIcon(UnrealMonsterBrowser::StyleName, UnrealMonsterBrowser::IconName),
            FUIAction(FExecuteAction::CreateRaw(this, &FUnrealMonsterBrowserModule::OpenBrowserWindow)));
    }
}

void FUnrealMonsterBrowserModule::OpenBrowserWindow()
{
    if (bShuttingDown)
    {
        return;
    }

    TSharedPtr<SWebBrowser> BrowserWidget;
    TSharedRef<SWindow> LocalBrowserWindow = SNew(SWindow)
        .Title(FText::FromString(TEXT("Unreal Monster")))
        .ClientSize(FVector2D(1280.0f, 800.0f))
        .SupportsMaximize(true)
        .SupportsMinimize(true);

    LocalBrowserWindow->SetContent(
        SNew(SBorder)
        .Padding(0)
        [
            SNew(SVerticalBox)

            + SVerticalBox::Slot()
            .AutoHeight()
            .Padding(8.0f, 6.0f)
            [
                SNew(SHorizontalBox)

                + SHorizontalBox::Slot()
                .AutoWidth()
                .Padding(0.0f, 0.0f, 6.0f, 0.0f)
                [
                    SNew(SButton)
                    .Text(FText::FromString(TEXT("Reload")))
                    .OnClicked_Lambda([this]()
                    {
                        ReloadBrowser();
                        return FReply::Handled();
                    })
                ]

                + SHorizontalBox::Slot()
                .AutoWidth()
                .Padding(0.0f, 0.0f, 10.0f, 0.0f)
                [
                    SNew(SButton)
                    .Text(FText::FromString(TEXT("Open External")))
                    .OnClicked_Lambda([this]()
                    {
                        OpenExternalBrowser();
                        return FReply::Handled();
                    })
                ]

                + SHorizontalBox::Slot()
                .FillWidth(1.0f)
                .VAlign(VAlign_Center)
                [
                    SNew(STextBlock)
                    .Text(FText::FromString(UnrealMonsterBrowser::WebsiteUrl))
                ]
            ]

            + SVerticalBox::Slot()
            .FillHeight(1.0f)
            [
                SAssignNew(BrowserWidget, SWebBrowser)
                .InitialURL(UnrealMonsterBrowser::WebsiteUrl)
                .ShowControls(true)
                .ShowAddressBar(true)
                .ShowErrorMessage(true)
                .ShowInitialThrobber(true)
                .OnBeforeNavigation(SWebBrowser::FOnBeforeBrowse::CreateRaw(this, &FUnrealMonsterBrowserModule::HandleBeforeNavigation))
                .OnBeforePopup(FOnBeforePopupDelegate::CreateRaw(this, &FUnrealMonsterBrowserModule::HandleBeforePopup))
                .OnLoadCompleted(FSimpleDelegate::CreateRaw(this, &FUnrealMonsterBrowserModule::InjectInstallerJavascript))
                .OnLoadError(FSimpleDelegate::CreateRaw(this, &FUnrealMonsterBrowserModule::HandleBrowserLoadError))
            ]
        ]);

    ActiveBrowser = BrowserWidget;
    if (BrowserWidget.IsValid() && BrowserBridge)
    {
        BrowserWidget->BindUObject(TEXT("unrealmonster"), BrowserBridge, true);
    }

    FSlateApplication::Get().AddWindow(LocalBrowserWindow);
    BrowserWindow = LocalBrowserWindow;

}

void FUnrealMonsterBrowserModule::ReloadBrowser()
{
    if (const TSharedPtr<SWebBrowser> Browser = ActiveBrowser.Pin())
    {
        Browser->LoadURL(UnrealMonsterBrowser::WebsiteUrl);
    }
}

void FUnrealMonsterBrowserModule::OpenExternalBrowser() const
{
    FPlatformProcess::LaunchURL(*UnrealMonsterBrowser::WebsiteUrl, nullptr, nullptr);
}

void FUnrealMonsterBrowserModule::HandleBrowserLoadError()
{
    if (bShuttingDown)
    {
        return;
    }

    ShowMessage(
        FText::FromString(TEXT("Unreal Monster")),
        FText::FromString(TEXT("The embedded browser could not load Unreal Monster. Use Reload or Open External in the window toolbar.")));
}

void FUnrealMonsterBrowserModule::InjectInstallerJavascript()
{
    if (bShuttingDown)
    {
        return;
    }

    TSharedPtr<SWebBrowser> BrowserWidget = ActiveBrowser.Pin();
    if (!BrowserWidget.IsValid())
    {
        return;
    }

    static const FString Script = TEXT(R"JS(
        (function () {
            if (window.__unrealMonsterInstallHooked) {
                return;
            }
            window.__unrealMonsterInstallHooked = true;
            document.addEventListener('click', function (event) {
                var element = event.target;
                while (element && element.tagName !== 'A') {
                    element = element.parentElement;
                }
                if (!element || !element.href || element.href.indexOf('unrealmonster://install') !== 0) {
                    return;
                }
                event.preventDefault();
                event.stopPropagation();
                if (window.ue && window.ue.unrealmonster && window.ue.unrealmonster.install) {
                    window.ue.unrealmonster.install(element.href);
                }
            }, true);
        })();
    )JS");

    BrowserWidget->ExecuteJavascript(Script);
}

bool FUnrealMonsterBrowserModule::HandleBeforeNavigation(const FString& Url, const FWebNavigationRequest& Request)
{
    if (bShuttingDown)
    {
        return false;
    }

    return TryHandleInstallUrl(Url);
}

bool FUnrealMonsterBrowserModule::HandleBeforePopup(FString Url, FString Target)
{
    if (bShuttingDown)
    {
        return false;
    }

    return TryHandleInstallUrl(Url);
}

bool FUnrealMonsterBrowserModule::TryHandleInstallUrl(const FString& Url)
{
    if (bShuttingDown)
    {
        return false;
    }

    const bool bIsCustomInstallUrl = Url.StartsWith(UnrealMonsterBrowser::InstallScheme, ESearchCase::IgnoreCase);
    const bool bIsWebInstallUrl = Url.Contains(UnrealMonsterBrowser::WebInstallMarker, ESearchCase::IgnoreCase);

    if (!bIsCustomInstallUrl && !bIsWebInstallUrl)
    {
        return false;
    }

    const FString DownloadUrl = GetQueryValue(Url, TEXT("url"));
    const FString TypeValue = GetQueryValue(Url, TEXT("type"));
    const FString AssetName = GetQueryValue(Url, TEXT("name"));

    if (DownloadUrl.IsEmpty())
    {
        ShowMessage(
            FText::FromString(TEXT("Unreal Monster")),
            FText::FromString(TEXT("Install link is missing the url parameter.")));
        return true;
    }

    if (!DownloadUrl.StartsWith(TEXT("http://"), ESearchCase::IgnoreCase) && !DownloadUrl.StartsWith(TEXT("https://"), ESearchCase::IgnoreCase))
    {
        ShowMessage(
            FText::FromString(TEXT("Invalid Install Link")),
            FText::FromString(TEXT("The url parameter must be a real URL-encoded http/https link to a .zip file. Do not leave ENCODED_ZIP_URL as placeholder text.")));
        return true;
    }

    const EUnrealMonsterInstallType InstallType =
        TypeValue.Equals(TEXT("plugin"), ESearchCase::IgnoreCase)
            ? EUnrealMonsterInstallType::Plugin
            : EUnrealMonsterInstallType::Content;

    const FString Extension = GetDownloadExtension(DownloadUrl);
    if (Extension != TEXT(".zip"))
    {
        ShowMessage(
            FText::FromString(TEXT("Unsupported Archive")),
            FText::FromString(FString::Printf(TEXT("Unreal Monster can install .zip files only. This link points to '%s'. Please upload this asset as a .zip archive that starts with Content/."), *Extension)));
        return true;
    }

    DownloadAndInstallAsset(DownloadUrl, InstallType, AssetName);
    return true;
}

void FUnrealMonsterBrowserModule::DownloadAndInstallAsset(const FString& DownloadUrl, EUnrealMonsterInstallType InstallType, const FString& AssetName)
{
    if (bShuttingDown)
    {
        return;
    }

    const FString DownloadsDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("UnrealMonsterDownloads"));
    IFileManager::Get().MakeDirectory(*DownloadsDir, true);

    const FString CleanName = AssetName.IsEmpty() ? TEXT("UnrealMonsterAsset") : FPaths::MakeValidFileName(AssetName);
    const FString ArchiveExtension = GetDownloadExtension(DownloadUrl);
    const FString ZipPath = FPaths::Combine(DownloadsDir, CleanName + ArchiveExtension);

    BeginInstallNotification(FText::FromString(TEXT("Downloading asset...")));

    // Stream the HTTP response directly to disk instead of buffering the whole archive
    // in IHttpResponse::GetContent(). The response content buffer is TArray<uint8>, which
    // cannot safely hold downloads around/above 2 GiB.
    TSharedPtr<FArchive> DownloadStream = MakeShareable(IFileManager::Get().CreateFileWriter(*ZipPath));
    if (!DownloadStream.IsValid())
    {
        ShowMessage(
            FText::FromString(TEXT("Download Failed")),
            FText::FromString(TEXT("Could not create the temporary download file.")));
        FinishInstallNotification(FText::FromString(TEXT("Download failed.")), false);
        return;
    }

    TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Request = FHttpModule::Get().CreateRequest();
    ActiveDownloadRequest = Request;
    Request->SetURL(DownloadUrl);
    Request->SetVerb(TEXT("GET"));

    if (!Request->SetResponseBodyReceiveStream(DownloadStream.ToSharedRef()))
    {
        DownloadStream->Close();
        IFileManager::Get().Delete(*ZipPath);
        ActiveDownloadRequest.Reset();
        ShowMessage(
            FText::FromString(TEXT("Download Failed")),
            FText::FromString(TEXT("The HTTP backend could not stream the download to disk.")));
        FinishInstallNotification(FText::FromString(TEXT("Download failed.")), false);
        return;
    }

    Request->OnRequestProgress64().BindLambda(
        [this](FHttpRequestPtr ProgressRequest, uint64 BytesSent, uint64 BytesReceived)
        {
            if (bShuttingDown)
            {
                return;
            }

            float DownloadProgress = 0.0f;

            if (ProgressRequest.IsValid() && ProgressRequest->GetResponse().IsValid())
            {
                const FString ContentLengthHeader = ProgressRequest->GetResponse()->GetHeader(TEXT("Content-Length"));
                const int64 ContentLength = FCString::Atoi64(*ContentLengthHeader);
                if (ContentLength > 0)
                {
                    DownloadProgress = static_cast<float>(BytesReceived) / static_cast<float>(ContentLength);
                }
            }

            if (DownloadProgress <= 0.0f)
            {
                const float ApproxMegabytes = static_cast<float>(BytesReceived) / (1024.0f * 1024.0f);
                DownloadProgress = FMath::Clamp(ApproxMegabytes / 250.0f, 0.02f, 0.98f);
            }

            const float DownloadedMegabytes = static_cast<float>(BytesReceived) / (1024.0f * 1024.0f);
            UpdateInstallNotification(
                FText::FromString(FString::Printf(TEXT("Downloading Assets: %.1f MB"), DownloadedMegabytes)),
                0.0f);
        });
    Request->OnProcessRequestComplete().BindLambda(
        [this, ZipPath, InstallType, CleanName, DownloadStream](FHttpRequestPtr CompletedRequest, FHttpResponsePtr Response, bool bSucceeded)
        {
            ActiveDownloadRequest.Reset();

            const bool bStreamClosed = DownloadStream->Close();
            const bool bStreamError = DownloadStream->GetError() || !bStreamClosed;

            if (bShuttingDown)
            {
                return;
            }

            if (!bSucceeded || !Response.IsValid() || Response->GetResponseCode() < 200 || Response->GetResponseCode() >= 300 || bStreamError)
            {
                const int32 ResponseCode = Response.IsValid() ? Response->GetResponseCode() : 0;
                IFileManager::Get().Delete(*ZipPath);

                const FString FailureReason = bStreamError
                    ? FString(TEXT("Could not write the complete asset archive to disk."))
                    : FString::Printf(TEXT("Could not download asset. HTTP code: %d"), ResponseCode);

                ShowMessage(
                    FText::FromString(TEXT("Download Failed")),
                    FText::FromString(FailureReason));
                FinishInstallNotification(FText::FromString(TEXT("Download failed.")), false);
                return;
            }

            UpdateInstallNotification(FText::FromString(TEXT("Installing files into the project...")), 0.0f);
            InstallDownloadedZip(ZipPath, InstallType, CleanName);
        });

    if (!Request->ProcessRequest())
    {
        ActiveDownloadRequest.Reset();
        DownloadStream->Close();
        IFileManager::Get().Delete(*ZipPath);
        ShowMessage(
            FText::FromString(TEXT("Download Failed")),
            FText::FromString(TEXT("Could not start the HTTP download request.")));
        FinishInstallNotification(FText::FromString(TEXT("Download failed.")), false);
    }
}

void FUnrealMonsterBrowserModule::InstallDownloadedZip(const FString& ZipPath, EUnrealMonsterInstallType InstallType, const FString& AssetName)
{
    if (bShuttingDown)
    {
        return;
    }

    FString InstalledRoot;
    if (!ExtractZipFile(ZipPath, InstallType, InstalledRoot))
    {
        ShowMessage(
            FText::FromString(TEXT("Install Failed")),
            FText::FromString(TEXT("Could not install zip. Check that the archive starts with Content/ for assets or Plugins/ for plugins.")));
        FinishInstallNotification(FText::FromString(TEXT("Install failed. Check archive structure.")), false);
        return;
    }

    RescanInstalledContent(InstalledRoot);

    const FString TypeLabel = InstallType == EUnrealMonsterInstallType::Plugin ? TEXT("plugin") : TEXT("asset");
    FinishInstallNotification(
        FText::FromString(FString::Printf(TEXT("Installed %s: %s"), *TypeLabel, *AssetName)),
        true);
}

bool FUnrealMonsterBrowserModule::ExtractZipFile(const FString& ZipPath, EUnrealMonsterInstallType InstallType, FString& OutInstalledRoot)
{
    if (bShuttingDown)
    {
        return false;
    }

    IFileHandle* ZipHandle = FPlatformFileManager::Get().GetPlatformFile().OpenRead(*ZipPath);
    if (!ZipHandle)
    {
        return false;
    }

    FZipArchiveReader ZipReader(ZipHandle, GWarn);
    if (!ZipReader.IsValid())
    {
        return false;
    }

    bool bWroteAnyFile = false;
    TArray<FString> FileNames = ZipReader.GetFileNames();
    for (const FString& FileName : FileNames)
    {
        FString NormalizedFileName = FileName;
        NormalizedFileName.ReplaceInline(TEXT("\\"), TEXT("/"));

        if (bShuttingDown)
        {
            return false;
        }

        if (NormalizedFileName.EndsWith(TEXT("/")) || !IsSafeArchivePath(NormalizedFileName))
        {
            continue;
        }

        TArray<uint8> FileData;
        if (!ZipReader.TryReadFile(NormalizedFileName, FileData, GWarn))
        {
            return false;
        }

        if (WriteArchiveFile(NormalizedFileName, FileData, InstallType, OutInstalledRoot))
        {
            bWroteAnyFile = true;
        }
    }

    return bWroteAnyFile;
}

bool FUnrealMonsterBrowserModule::IsSafeArchivePath(const FString& ArchivePath) const
{
    return !ArchivePath.IsEmpty()
        && !ArchivePath.StartsWith(TEXT("/"))
        && !ArchivePath.Contains(TEXT(":"))
        && !ArchivePath.Contains(TEXT("../"))
        && !ArchivePath.Contains(TEXT("..\\"))
        && ArchivePath != TEXT("..");
}

bool FUnrealMonsterBrowserModule::WriteArchiveFile(const FString& ArchivePath, const TArray<uint8>& Data, EUnrealMonsterInstallType InstallType, FString& OutInstalledRoot) const
{
    FString RelativePath = ArchivePath;
    FString DestinationRoot;

    if (InstallType == EUnrealMonsterInstallType::Content)
    {
        if (!RelativePath.RemoveFromStart(TEXT("Content/"), ESearchCase::IgnoreCase))
        {
            return false;
        }

        DestinationRoot = FPaths::ProjectContentDir();
        if (OutInstalledRoot.IsEmpty())
        {
            FString FirstFolder;
            RelativePath.Split(TEXT("/"), &FirstFolder, nullptr);
            OutInstalledRoot = FirstFolder.IsEmpty() ? TEXT("/Game") : TEXT("/Game/") + FirstFolder;
        }
    }
    else
    {
        RelativePath.RemoveFromStart(TEXT("Plugins/"), ESearchCase::IgnoreCase);
        DestinationRoot = FPaths::Combine(FPaths::ProjectDir(), TEXT("Plugins"));
    }

    if (RelativePath.IsEmpty() || !IsSafeArchivePath(RelativePath))
    {
        return false;
    }

    const FString DestinationPath = FPaths::ConvertRelativePathToFull(FPaths::Combine(DestinationRoot, RelativePath));
    const FString DestinationRootFull = FPaths::ConvertRelativePathToFull(DestinationRoot);

    if (!DestinationPath.StartsWith(DestinationRootFull))
    {
        return false;
    }

    IFileManager::Get().MakeDirectory(*FPaths::GetPath(DestinationPath), true);
    return FFileHelper::SaveArrayToFile(Data, *DestinationPath);
}

void FUnrealMonsterBrowserModule::RescanInstalledContent(const FString& InstalledRoot) const
{
    if (!InstalledRoot.StartsWith(TEXT("/Game")))
    {
        return;
    }

    FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
    TArray<FString> PathsToScan;
    PathsToScan.Add(InstalledRoot);
    AssetRegistryModule.Get().ScanPathsSynchronous(PathsToScan, true);
}

void FUnrealMonsterBrowserModule::ShowMessage(const FText& Title, const FText& Message) const
{
    FMessageDialog::Open(EAppMsgType::Ok, Message, Title);
}

void FUnrealMonsterBrowserModule::BeginInstallNotification(const FText& Message)
{
    if (bShuttingDown)
    {
        return;
    }

    InstallStatusText.Reset();

    TSharedRef<SWindow> ProgressWindow = SNew(SWindow)
        .Title(FText::FromString(TEXT("Unreal Monster Installer")))
        .ClientSize(FVector2D(440.0f, 90.0f))
        .SupportsMaximize(false)
        .SupportsMinimize(false)
        .SizingRule(ESizingRule::FixedSize);

    ProgressWindow->SetContent(
        SNew(SBox)
        .Padding(18.0f)
        [
            SNew(SVerticalBox)

            + SVerticalBox::Slot()
            .AutoHeight()
            [
                SAssignNew(InstallStatusText, STextBlock)
                .Text(Message)
            ]
        ]);

    InstallProgressWindow = ProgressWindow;
    FSlateApplication::Get().AddWindow(ProgressWindow);
}

void FUnrealMonsterBrowserModule::UpdateInstallNotification(const FText& Message, float Progress)
{
    (void)Progress;

    if (bShuttingDown)
    {
        return;
    }

    if (InstallStatusText.IsValid())
    {
        InstallStatusText->SetText(Message);
    }
}

void FUnrealMonsterBrowserModule::FinishInstallNotification(const FText& Message, bool bSucceeded)
{
    if (bShuttingDown)
    {
        return;
    }

    if (InstallStatusText.IsValid())
    {
        InstallStatusText->SetText(Message);
    }

    const TWeakPtr<SWindow> WeakWindow = InstallProgressWindow;
    if (CloseProgressTickerHandle.IsValid())
    {
        FTSTicker::RemoveTicker(CloseProgressTickerHandle);
        CloseProgressTickerHandle.Reset();
    }

    CloseProgressTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
        FTickerDelegate::CreateLambda([WeakWindow](float)
        {
            if (const TSharedPtr<SWindow> Window = WeakWindow.Pin())
            {
                Window->RequestDestroyWindow();
            }
            return false;
        }),
        bSucceeded ? 1.75f : 3.0f);
}

IMPLEMENT_MODULE(FUnrealMonsterBrowserModule, UnrealMonsterBrowser)
