#include "GlistCodeGateTestProbe.h"
#include "GlistCodeGate.h"
#include "GlistCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"
AGlistCodeGateTestProbe::AGlistCodeGateTestProbe(){PrimaryActorTick.bCanEverTick=true;}
void AGlistCodeGateTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
 if(Blocker)Blocker->Destroy();
 UE_LOG(LogTemp,Display,TEXT("GLIST_CODE_GATE_TEST %s reason=%s fraction=%.3f net=%d"),Pass?TEXT("PASS"):TEXT("FAIL"),Reason,Gate?Gate->GetOpenFraction():-1,GetNetMode());
 FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);SetActorTickEnabled(false);
}
void AGlistCodeGateTestProbe::Tick(float Dt)
{
 Super::Tick(Dt);Total+=Dt;Elapsed+=Dt;
 const bool Net=FParse::Param(FCommandLine::Get(),TEXT("GlistGateNetTest"));
 const bool Review=FParse::Param(FCommandLine::Get(),TEXT("GlistGateReview"));
 const bool UX=FParse::Param(FCommandLine::Get(),TEXT("GlistGateUXTest"));
 if(Total>65&&!Review&&(!Net||GetNetMode()==NM_Client)){Finish(false,TEXT("timeout"));return;}
 if(!Gate)for(TActorIterator<AGlistCodeGate> It(GetWorld());It;++It){Gate=*It;break;}
 if(!Gate||!Gate->Keypad)return;
 FVector Near=Gate->Keypad->GetActorLocation()+FVector(0,125,-38);
 if(Net&&GetNetMode()!=NM_Client)
 {
  for(TActorIterator<AGlistCharacter> It(GetWorld());It;++It)if(!It->ActorHasTag(TEXT("GateTestPlaced"))){It->SetActorLocation(Near,false,nullptr,ETeleportType::TeleportPhysics);It->Tags.Add(TEXT("GateTestPlaced"));}
  return;
 }
 PC=UGameplayStatics::GetPlayerController(GetWorld(),0);if(!PC)return;
 User=Cast<AGlistCharacter>(PC->GetPawn());if(!User||Total<2)return;
 if(Phase>0&&!Gate->Frame->GetComponentTransform().Equals(InitialFrame,.01)){Finish(false,TEXT("frame_moved"));return;}
 auto Aim=[&]{FVector Eye;FRotator View;User->GetActorEyesViewPoint(Eye,View);PC->SetControlRotation((Gate->Keypad->GetActorLocation()-Eye).Rotation());};
 if(Phase==0)
 {
  if(UX&&!Gate->SuccessSound){Finish(false,TEXT("UX_success_sound_missing"));return;}
  InitialFrame=Gate->Frame->GetComponentTransform();
  if(!Net)
  {
   User->SetActorLocation(Near+FVector(600,0,0),false,nullptr,ETeleportType::TeleportPhysics);
   if(Gate->Submit(User,TEXT("0000"))){Finish(false,TEXT("distance_validation"));return;}
   User->SetActorLocation(Near,false,nullptr,ETeleportType::TeleportPhysics);
  }
  Aim();if(!Gate->CanUse(User,true)){if(Net&&Total<8)return;Finish(false,TEXT("keypad_unreachable"));return;}
  if(UX){Phase=8;Elapsed=0;return;}
  User->Interact();if(!User->IsGateKeypadOpen()){Finish(false,TEXT("E_interface"));return;}
  if(Review){Phase=99;return;}
  User->SubmitGateCode(Gate,TEXT("1234"));Next();return;
 }
 if(UX)
 {
  auto Screenshot=[](const TCHAR* Name){FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/Name,true,false);};
  auto Type=[](const TArray<FKey>& Keys)
  {
   for(const FKey& Key:Keys)
   {
    FKeyEvent Event(Key,FModifierKeysState(),0,false,0,0);
    FSlateApplication::Get().ProcessKeyDownEvent(Event);
    FSlateApplication::Get().ProcessKeyUpEvent(Event);
   }
  };
  if(Phase==8&&Elapsed>.6f){Screenshot(TEXT("Keypad_Hint.png"));Phase=80;Elapsed=0;return;}
  if(Phase==80&&Elapsed>.2f){PC->SetControlRotation(PC->GetControlRotation()+FRotator(0,55,0));Phase=81;Elapsed=0;return;}
  if(Phase==81&&Elapsed>.6f){Screenshot(TEXT("Keypad_Hint_Hidden.png"));Phase=82;Elapsed=0;return;}
  if(Phase==82&&Elapsed>.2f){Aim();Phase=9;Elapsed=0;return;}
  if(Phase==9&&Elapsed>.3f){User->Interact();if(!User->IsGateKeypadOpen()){Finish(false,TEXT("UX_open"));return;}Phase=10;Elapsed=0;return;}
  if(Phase==10&&Elapsed>.5f){Screenshot(TEXT("Keypad_Waiting.png"));Phase=11;Elapsed=0;return;}
  if(Phase==11&&Elapsed>.3f){Type({EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four});Phase=12;Elapsed=0;return;}
  if(Phase==12&&Elapsed>.3f){Screenshot(TEXT("Keypad_Error.png"));Phase=13;Elapsed=0;return;}
  if(Phase==13&&Elapsed>1.f)
  {
   if(Gate->IsOpen()||!User->IsGateKeypadOpen()){Finish(false,TEXT("UX_wrong_code"));return;}
   Type({EKeys::NumPadZero,EKeys::NumPadZero,EKeys::NumPadZero,EKeys::NumPadZero});Phase=14;Elapsed=0;return;
  }
  if(Phase==14&&Elapsed>.25f){Screenshot(TEXT("Keypad_Success.png"));Phase=15;Elapsed=0;return;}
  if(Phase==15&&Elapsed>2.f)
  {
   if(!Gate->IsOpen()||User->IsGateKeypadOpen()||Gate->GetOpenFraction()<.999f){Finish(false,TEXT("UX_auto_submit_close"));return;}
   Finish(true,TEXT("UX_keyboard_numpad_auto_submit_wrong_then_right_close"));return;
  }
  return;
 }
 if(Phase==1&&Elapsed>1)
 {
  if(Gate->IsOpen()||Gate->GetOpenFraction()>.001){Finish(false,TEXT("wrong_code"));return;}
  User->SubmitGateCode(Gate,TEXT("0000"));Next();return;
 }
 if(Phase==2)
 {
  float F=Gate->GetOpenFraction();Intermediate|=F>.05&&F<.95;
  if(Elapsed>2.5)
  {
   if(F<.999||!Intermediate||User->IsGateKeypadOpen()){Finish(false,TEXT("open_blend_and_ui_cleanup"));return;}
   Next();return;
  }
 }
 if(Phase==3)
 {
  if(Gate->GetOpenFraction()<.999){Finish(false,TEXT("gate_should_stay_open"));return;}
  if(Elapsed>17)
  {
   Finish(true,Net?TEXT("client_code_replicated_animation_fixed_frame_stays_open"):TEXT("distance_wrong_code_E_ui_easing_fixed_frame_stays_open"));return;
  }
 }
 if(Review&&Phase==99&&!User->IsGateKeypadOpen()&&Gate->IsOpen())
 {
  User->SetActorLocation(Gate->GetActorLocation()+FVector(400,0,90),false,nullptr,ETeleportType::TeleportPhysics);
  FVector Eye;FRotator View;User->GetActorEyesViewPoint(Eye,View);PC->SetControlRotation((Gate->GetActorLocation()+FVector(0,0,175)-Eye).Rotation());Phase=100;
 }
}
