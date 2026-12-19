#if WITH_DEV_AUTOMATION_TESTS
#include "GlistGameplaySettings.h"
#include "GlistSettingsPanel.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Misc/ScopeExit.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Sound/AudioSettings.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundClass.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SWindow.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SBox.h"
#include "Styling/CoreStyle.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Engine/Engine.h"
#include "AudioDevice.h"
#include "AudioThread.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGlistAudioPreferencesTest,"Glist.Audio.PersistenceAndRouting",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FGlistAudioPreferencesTest::RunTest(const FString&)
{
 auto* S=UGlistGameplaySettings::Get();const float Music=S->MusicVolume,Effects=S->EffectsVolume;
 ON_SCOPE_EXIT{S->MusicVolume=Music;S->EffectsVolume=Effects;};
 S->MusicVolume=.73f;S->EffectsVolume=.12f;
 const FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("AudioPreferencesTest.ini"));
 S->SaveConfig(CPF_Config,*File);
 auto* Reloaded=NewObject<UGlistGameplaySettings>();Reloaded->LoadConfig(nullptr,*File);
 TestEqual(TEXT("Music survives reload"),Reloaded->MusicVolume,.73f);
 TestEqual(TEXT("Effects survive reload independently"),Reloaded->EffectsVolume,.12f);
 IFileManager::Get().Delete(*File);
 S->MusicVolume=-2;S->EffectsVolume=4;UGlistGameplaySettings::Get();
 TestEqual(TEXT("Mute lower bound"),S->MusicVolume,0.f);TestEqual(TEXT("Maximum upper bound"),S->EffectsVolume,1.f);
 auto* EffectsClass=LoadObject<USoundClass>(nullptr,TEXT("/Game/Prison/Audio/Settings/SC_Effects.SC_Effects"));
 auto* MusicClass=S->GetMusicSoundClass();
 TestNotNull(TEXT("Effects bus"),EffectsClass);TestNotNull(TEXT("Music bus"),MusicClass);
 if(!EffectsClass||!MusicClass)return false;
 TestTrue(TEXT("Music and effects are separate roots"),EffectsClass!=MusicClass&&!EffectsClass->ParentClass&&!MusicClass->ParentClass);
 TestEqual(TEXT("Unassigned future sounds use effects bus"),GetDefault<UAudioSettings>()->DefaultSoundClassName.ToString(),EffectsClass->GetPathName());
 for(const TCHAR* Path:{TEXT("/Game/Prison/Audio/Footsteps/S_Footstep_SoftWalk_01"),TEXT("/Game/Prison/Audio/Footsteps/S_Footstep_SoftRun_01"),TEXT("/Game/Prison/Audio/S_KeypadSoftTap"),TEXT("/Game/Prison/Audio/S_KeypadSuccess")})
 {
  auto* Sound=LoadObject<USoundBase>(nullptr,Path);
  TestTrue(FString::Printf(TEXT("Effects routing: %s"),Path),Sound&&(!Sound->GetSoundClass()||Sound->GetSoundClass()==EffectsClass));
 }
 return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGlistAudioMixerTest,"Glist.Audio.MixerIndependence",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FGlistAudioMixerTest::RunTest(const FString&)
{
 UWorld* World=nullptr;
 for(const auto& Context:GEngine->GetWorldContexts())if(Context.World()){World=Context.World();break;}
 if(!World||!World->GetAudioDevice().IsValid()){AddError(TEXT("Run mixer test with audio enabled (without -nosound)."));return false;}
 auto Device=World->GetAudioDevice();auto* S=UGlistGameplaySettings::Get();
 const float OriginalMusic=S->MusicVolume,OriginalEffects=S->EffectsVolume;
 auto* Music=S->GetMusicSoundClass();
 auto* Effects=LoadObject<USoundClass>(nullptr,TEXT("/Game/Prison/Audio/Settings/SC_Effects.SC_Effects"));
 auto Check=[this,Device,Music,Effects](float ExpectedMusic,float ExpectedEffects)
 {
  FVector2D Volume(-1,-1);
  FAudioThread::RunCommandOnAudioThread([Device,Music,Effects,&Volume]() mutable {
   if(auto* P=Device->GetSoundClassCurrentProperties(Music))Volume.X=P->Volume;
   if(auto* P=Device->GetSoundClassCurrentProperties(Effects))Volume.Y=P->Volume;
  });
  FAudioCommandFence Fence;Fence.BeginFence();Fence.Wait();
  TestTrue(FString::Printf(TEXT("Music mix gain %.3f (actual %.3f)"),ExpectedMusic,Volume.X),FMath::IsNearlyEqual(float(Volume.X),ExpectedMusic,.02f));
  TestTrue(FString::Printf(TEXT("Effects mix gain %.3f (actual %.3f)"),ExpectedEffects,Volume.Y),FMath::IsNearlyEqual(float(Volume.Y),ExpectedEffects,.02f));
 };
 S->MusicVolume=0;S->EffectsVolume=.6f;S->ApplyAudio(World);
 ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.4f));
 ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Check,S,World](){
  Check(0,2);S->MusicVolume=1;S->EffectsVolume=0;S->ApplyAudio(World);return true;
 }));
 ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.4f));
 ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Check,S,World,OriginalMusic,OriginalEffects](){
  Check(1.f/.3f,0);S->MusicVolume=OriginalMusic;S->EffectsVolume=OriginalEffects;S->ApplyAudio(World);return true;
 }));
 return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGlistAudioMenuTest,"Glist.Audio.MenuControls",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FGlistAudioMenuTest::RunTest(const FString&)
{
 auto* S=UGlistGameplaySettings::Get();const float Music=S->MusicVolume,Effects=S->EffectsVolume,FOV=S->FieldOfView;
 ON_SCOPE_EXIT{S->MusicVolume=Music;S->EffectsVolume=Effects;S->SaveConfig();};
 S->MusicVolume=.3f;S->EffectsVolume=.3f;
 auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Prison/UI/M_PauseReferenceGraphics"));
 auto* Texture=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Prison/UI/T_SettingsMenuReference"));
 if(!Material||!Texture){AddError(TEXT("Settings artwork missing"));return false;}
 TArray<TObjectPtr<UMaterialInstanceDynamic>> Resources;
 auto* Highlight=UMaterialInstanceDynamic::Create(Material,GetTransientPackage());Resources.Add(Highlight);
 Highlight->SetVectorParameterValue(TEXT("Rect"),FLinearColor(106.f/1672,297.f/941,490.f/1672,49.f/941));
 Highlight->SetScalarParameterValue(TEXT("Mode"),2.f);
 FSlateBrush Brush;Brush.SetResourceObject(Highlight);Brush.DrawAs=ESlateBrushDrawType::Image;
 bool Back=false;
 auto Panel=MakeGlistSettingsPanel(nullptr,Texture,Material,Brush,Resources,FSimpleDelegate::CreateLambda([&Back]{Back=true;}));
 auto Key=[&](FKey K){Panel->OnKeyDown(FGeometry(),FKeyEvent(K,FModifierKeysState(),0,false,0,0));};
 Key(EKeys::Tab);Key(EKeys::Left);
 TestTrue(TEXT("Music changes from 30 to 29 percent"),FMath::IsNearlyEqual(S->MusicVolume,.29f));
 TestEqual(TEXT("Music leaves effects unchanged"),S->EffectsVolume,.3f);
 Key(EKeys::Down);Key(EKeys::Right);
 TestTrue(TEXT("Effects change independently"),FMath::IsNearlyEqual(S->EffectsVolume,.31f));
 S->EffectsVolume=0;Key(EKeys::Left);TestEqual(TEXT("Effects mute"),S->EffectsVolume,0.f);
 S->EffectsVolume=1;Key(EKeys::Right);TestEqual(TEXT("Effects maximum"),S->EffectsVolume,1.f);
 Key(EKeys::R);TestEqual(TEXT("Audio reset music"),S->MusicVolume,.3f);TestEqual(TEXT("Audio reset effects"),S->EffectsVolume,.3f);
 TestEqual(TEXT("Audio reset preserves gameplay FOV"),S->FieldOfView,FOV);
 Key(EKeys::Escape);TestTrue(TEXT("Escape returns to pause"),Back);
 if(FParse::Param(FCommandLine::Get(),TEXT("GlistAudioPreview")))
 {
  auto Window=SNew(SWindow).Title(FText::FromString(TEXT("Audio settings preview"))).ClientSize(FVector2D(1280,720)).CreateTitleBar(false)
   [SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor(.025f,.023f,.019f,1)).Padding(0)
    [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SBox).WidthOverride(1672).HeightOverride(941)[Panel]]]];
  FSlateApplication::Get().AddWindow(Window);
  ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.f));
  ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Window,Resources](){
   TArray<FColor> Pixels;FIntVector Size;
   if(FSlateApplication::Get().TakeScreenshot(Window,Pixels,Size))
   {TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(Size.X,Size.Y,Pixels,PNG);FFileHelper::SaveArrayToFile(PNG,*(FPaths::ProjectSavedDir()/TEXT("AudioSettingsPreview.png")));}
   Window->RequestDestroyWindow();return true;
  }));
 }
 return true;
}
#endif
