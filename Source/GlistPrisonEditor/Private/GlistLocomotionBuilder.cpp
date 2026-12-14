#include "GlistLocomotionBuilder.h"
#include "GlistAnimInstance.h"
#include "GlistCharacter.h"
#include "GlistCoopGameMode.h"
#include "AnimGraphNode_GlistGroundFeet.h"
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimBlueprintGeneratedClass.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/BlendSpace.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "AnimationBlueprintLibrary.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AnimGraphNode_Root.h"
#include "AnimGraphNode_StateMachine.h"
#include "AnimGraphNode_StateResult.h"
#include "AnimGraphNode_TransitionResult.h"
#include "AnimGraphNode_SequencePlayer.h"
#include "AnimGraphNode_BlendSpacePlayer.h"
#include "AnimGraphNode_ModifyBone.h"
#include "AnimGraphNode_TwoBoneIK.h"
#include "AnimGraphNode_LocalToComponentSpace.h"
#include "AnimGraphNode_ComponentToLocalSpace.h"
#include "AnimStateNode.h"
#include "AnimStateEntryNode.h"
#include "AnimStateTransitionNode.h"
#include "AnimationStateMachineGraph.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNodeUtils.h"
#include "EdGraphSchema_K2.h"
#include "K2Node_VariableGet.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "KismetCompiler.h"
#include "GameFramework/GameModeBase.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"
#include "HAL/FileManager.h"

namespace
{
void Save(UObject* Object)
{
    UPackage* Package=Object->GetOutermost();
    Package->MarkAsFullyLoaded();
    Package->MarkPackageDirty();
    const FString File=FPackageName::LongPackageNameToFilename(Package->GetName(),FPackageName::GetAssetPackageExtension());
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(File),true);
    FSavePackageArgs Args; Args.TopLevelFlags=RF_Public|RF_Standalone;
    check(UPackage::SavePackage(Package,Object,*File,Args));
}
template<class T> T* NewAsset(const FString& Path)
{
    UPackage* Package=CreatePackage(*Path);
    T* Object=NewObject<T>(Package,*FPackageName::GetLongPackageAssetName(Path),RF_Public|RF_Standalone);
    FAssetRegistryModule::AssetCreated(Object);
    return Object;
}
template<class T, class Configure> T* Node(UEdGraph* Graph, Configure Config)
{
    FGraphNodeCreator<T> Creator(*Graph);
    T* Result=Creator.CreateNode(); Config(Result); Creator.Finalize();
    Result->NodePosX=Graph->Nodes.Num()%6*300; Result->NodePosY=Graph->Nodes.Num()/6*210;
    return Result;
}
template<class T> T* Node(UEdGraph* Graph) { return Node<T>(Graph,[](T*){}); }
UEdGraphPin* Pin(UEdGraphNode* N,FName Name,EEdGraphPinDirection Direction)
{
    UEdGraphPin* P=N->FindPin(Name,Direction);
    if (!P && Direction==EGPD_Output)
    {
        TArray<UEdGraphPin*> Outputs; for (UEdGraphPin* Candidate:N->Pins) if (Candidate->Direction==EGPD_Output) Outputs.Add(Candidate);
        if (Outputs.Num()==1) P=Outputs[0];
    }
    checkf(P,TEXT("Missing pin %s on %s"),*Name.ToString(),*N->GetClass()->GetName());
    return P;
}
void Connect(UEdGraphNode* From,FName Output,UEdGraphNode* To,FName Input)
{
    check(From->GetGraph()->GetSchema()->TryCreateConnection(Pin(From,Output,EGPD_Output),Pin(To,Input,EGPD_Input)));
}
void Expose(UAnimGraphNode_Base* N,FName Property)
{
    for (int32 I=0;I<N->ShowPinForProperties.Num();++I)
        if (N->ShowPinForProperties[I].PropertyName==Property) { N->SetPinVisibility(true,I); break; }
    N->ReconstructNode();
}
void Variable(UEdGraph* Graph,FName Name,UEdGraphNode* Target,FName Input)
{
    auto* Get=Node<UK2Node_VariableGet>(Graph,[&](auto* N){ N->VariableReference.SetSelfMember(Name); });
    Connect(Get,Name,Target,Input);
}
FTransform BoneCS(UAnimSequence* Anim,FName Bone,int32 Frame)
{
    const auto& Ref=Anim->GetSkeleton()->GetReferenceSkeleton();
    int32 Index=Ref.FindBoneIndex(Bone);
    FTransform Transform=FTransform::Identity;
    const IAnimationDataModel* Model=Anim->GetDataModel();
    while (Index!=INDEX_NONE)
    {
        const FName Name=Ref.GetBoneName(Index);
        const FTransform Local=Model->IsValidBoneTrackName(Name) ? Model->GetBoneTrackTransform(Name,FFrameNumber(Frame)) : Ref.GetRefBonePose()[Index];
        Transform=Transform*Local;
        Index=Ref.GetParentIndex(Index);
    }
    return Transform;
}
void FootCurves(UAnimSequence* Anim,bool bMarkers)
{
    UAnimationBlueprintLibrary::RemoveAllAnimationSyncMarkers(Anim);
    if (bMarkers) UAnimationBlueprintLibrary::AddAnimationNotifyTrack(Anim,TEXT("FootContacts"),FLinearColor::Yellow);
    const int32 Count=Anim->GetDataModel()->GetNumberOfKeys();
    const FFrameRate Rate=Anim->GetDataModel()->GetFrameRate();
    for (int32 Side=0;Side<2;++Side)
    {
        const FName Bone=Side==0 ? TEXT("mixamorig_LeftFoot") : TEXT("mixamorig_RightFoot");
        const FName Curve=Side==0 ? TEXT("FootPlant_L") : TEXT("FootPlant_R");
        TArray<float> Heights,Times,Values;
        float Minimum=BIG_NUMBER;
        for (int32 F=0;F<Count;++F) { const float Height=BoneCS(Anim,Bone,F).GetLocation().Z; Heights.Add(Height); Minimum=FMath::Min(Minimum,Height); }
        for (int32 F=0;F<Count;++F)
        {
            Times.Add(Rate.AsSeconds(FFrameTime(F)));
            Values.Add(1.f-FMath::SmoothStep(Minimum+2.f,Minimum+9.f,Heights[F]));
        }
        UAnimationBlueprintLibrary::RemoveCurve(Anim,Curve);
        UAnimationBlueprintLibrary::AddCurve(Anim,Curve);
        UAnimationBlueprintLibrary::AddFloatCurveKeys(Anim,Curve,Times,Values);
        if (bMarkers)
        {
            for (int32 F=1;F<Count-1;++F)
                if (Values[F]>.65f && Values[F-1]<=.65f) UAnimationBlueprintLibrary::AddAnimationSyncMarker(Anim,Side==0 ? TEXT("PlantL") : TEXT("PlantR"),Times[F],TEXT("FootContacts"));
        }
    }
}
UAnimSequence* Clip(UAnimSequence* Source,const FString& Path,bool bTurn=false,bool bAir=false,float Start=0.f,float End=-1.f,bool bLand=false)
{
    UPackage* Package=CreatePackage(*Path);
    UAnimSequence* Result=CastChecked<UAnimSequence>(StaticDuplicateObject(Source,Package,*FPackageName::GetLongPackageAssetName(Path)));
    FAssetRegistryModule::AssetCreated(Result);
    IAnimationDataController& Controller=Result->GetController();
    Controller.OpenBracket(NSLOCTEXT("Glist","Normalize","Prepare in-place locomotion"));
    int32 Frames=Result->GetDataModel()->GetNumberOfFrames();
    const FFrameRate Rate=Result->GetDataModel()->GetFrameRate();
    int32 Last=End<0 ? Frames : FMath::Clamp(Rate.AsFrameTime(End).RoundToFrame().Value,2,Frames);
    int32 First=FMath::Clamp(Rate.AsFrameTime(Start).RoundToFrame().Value,0,Last-1);
    if (Last<Frames) Controller.ResizeInFrames(FFrameNumber(Last),FFrameNumber(Last),FFrameNumber(Frames));
    if (First>0) Controller.ResizeInFrames(FFrameNumber(Last-First),FFrameNumber(0),FFrameNumber(First));
    const auto& Ref=Result->GetSkeleton()->GetReferenceSkeleton();
    const FName Root=Ref.GetBoneName(0);
    const FTransform Reference=Ref.GetRefBonePose()[0];
    TArray<FTransform> Keys; Result->GetDataModel()->GetBoneTrackTransforms(Root,Keys);
    TArray<FVector3f> Positions,Scales; TArray<FQuat4f> Rotations;
    const float LandingBase=Keys.IsEmpty() ? Reference.GetLocation().Z : Keys.Last().GetLocation().Z;
    for (const FTransform& Key:Keys)
    {
        FVector P=Key.GetLocation(); P.X=Reference.GetLocation().X; P.Y=Reference.GetLocation().Y;
        if (bAir) P.Z=Reference.GetLocation().Z;
        if (bLand) P.Z=Reference.GetLocation().Z+(Key.GetLocation().Z-LandingBase);
        FRotator Rotation=Key.GetRotation().Rotator();
        if (bTurn || bAir) Rotation.Yaw=Reference.Rotator().Yaw;
        Positions.Add(FVector3f(P)); Rotations.Add(FQuat4f(Rotation.Quaternion())); Scales.Add(FVector3f(Key.GetScale3D()));
    }
    Controller.SetBoneTrackKeys(Root,Positions,Rotations,Scales);
    Controller.CloseBracket();
    Result->bEnableRootMotion=false;
    Result->bForceRootLock=false; // Hips is the root: retain vertical bob and weight transfer.
    if (!bAir) FootCurves(Result,!bTurn && !bLand);
    Result->PostEditChange(); Save(Result);
    return Result;
}
UAnimStateNode* State(UAnimationStateMachineGraph* Graph,const FString& Name)
{
    auto* Result=Node<UAnimStateNode>(Graph);
    FBlueprintEditorUtils::RenameGraph(Result->BoundGraph,Name);
    return Result;
}
void Sequence(UAnimStateNode* State,UAnimSequence* Anim,bool bLoop)
{
    auto* Player=Node<UAnimGraphNode_SequencePlayer>(State->BoundGraph,[&](auto* N){ N->Node.SetSequence(Anim); N->Node.SetLoopAnimation(bLoop); });
    Connect(Player,TEXT("Pose"),State->GetResultNodeInsideState(),TEXT("Result"));
}
void Transition(UAnimStateNode* From,UAnimStateNode* To,FName Condition,float Duration=.15f)
{
    auto* T=Node<UAnimStateTransitionNode>(From->GetGraph());
    T->CreateConnections(From,To);
    T->CrossfadeDuration=Duration;
    T->BlendMode=EAlphaBlendOption::HermiteCubic;
    UAnimGraphNode_TransitionResult* Result=nullptr;
    for (UEdGraphNode* N:T->BoundGraph->Nodes) if (auto* R=Cast<UAnimGraphNode_TransitionResult>(N)) Result=R;
    check(Result);
    Variable(T->BoundGraph,Condition,Result,TEXT("bCanEnterTransition"));
}
UAnimGraphNode_ModifyBone* AddBoneControl(UEdGraph* Graph,UEdGraphNode* Previous,FName Bone,FName Value,bool bTranslation=false,FName Alpha=NAME_None)
{
    auto* M=Node<UAnimGraphNode_ModifyBone>(Graph,[&](auto* N)
    {
        N->Node.BoneToModify.BoneName=Bone;
        N->Node.RotationMode=bTranslation ? BMM_Ignore : BMM_Additive;
        N->Node.TranslationMode=bTranslation ? BMM_Additive : BMM_Ignore;
        N->Node.ScaleMode=BMM_Ignore;
        N->Node.RotationSpace=BCS_ComponentSpace;
        N->Node.TranslationSpace=BCS_ComponentSpace;
    });
    Expose(M,bTranslation ? TEXT("Translation") : TEXT("Rotation"));
    Variable(Graph,Value,M,bTranslation ? TEXT("Translation") : TEXT("Rotation"));
    if (!Alpha.IsNone()) { Expose(M,TEXT("Alpha")); Variable(Graph,Alpha,M,TEXT("Alpha")); }
    Connect(Previous,TEXT("ComponentPose"),M,TEXT("ComponentPose"));
    return M;
}
}

FString UGlistLocomotionBuilder::BuildDoraLocomotion(USkeletalMesh* Mesh,UAnimSequence* Idle,UAnimSequence* Walk,UAnimSequence* Run,const FString& Destination)
{
    if(!Mesh||!Idle||!Walk||!Run||Mesh->GetSkeleton()!=Idle->GetSkeleton()||Idle->GetSkeleton()!=Run->GetSkeleton()||Walk->GetSkeleton()!=Idle->GetSkeleton())return TEXT("ERROR: Dora skeletons must match");
    auto* Blend=NewAsset<UBlendSpace1D>(Destination/TEXT("BS_Dora_Locomotion"));
    Blend->SetSkeleton(Mesh->GetSkeleton());
    auto& Parameter=const_cast<FBlendParameter&>(Blend->GetBlendParameter(0));
    Parameter.DisplayName=TEXT("Speed cm/s");Parameter.Min=0;Parameter.Max=450;Parameter.GridNum=9;
    Blend->InterpolationParam[0].InterpolationTime=.12f;
    Blend->TargetWeightInterpolationSpeedPerSec=8.f;
    Blend->AddSample(Idle,FVector::ZeroVector);
    Blend->AddSample(Walk,FVector(220,0,0));
    const int32 RunIndex=Blend->AddSample(Run,FVector(450,0,0));
    const_cast<FBlendSample&>(Blend->GetBlendSample(RunIndex)).RateScale=1.2f;
    Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Save(Blend);
    return TEXT("SUCCESS: Dora Idle_9, Walking and Run_02 at 1.2x playback; movement speeds unchanged");
}
FString UGlistLocomotionBuilder::BuildInmateLocomotion(USkeletalMesh* Mesh,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination)
{
    if (!Mesh || !Mesh->GetSkeleton()) return TEXT("ERROR: missing skeletal mesh");
    const TCHAR* Required[]={TEXT("Idle_11"),TEXT("Walking"),TEXT("Running"),TEXT("Walk_Backward"),TEXT("Idle_Turn_Left"),TEXT("Idle_Turn_Right"),TEXT("Regular_Jump"),TEXT("Back_Jump")};
    for (const TCHAR* Name:Required) if (!Clips.Contains(FName(Name)) || !Clips[FName(Name)]) return TEXT("ERROR: missing ")+FString(Name);
    auto Prepare=[&](FName Name) { return Clip(Clips[Name],Destination/TEXT("Animations")/(TEXT("A_")+Name.ToString()),Name.ToString().Contains(TEXT("Turn"))); };
    UAnimSequence* Idle=Prepare(TEXT("Idle_11"));
    UAnimSequence* Walk=Prepare(TEXT("Walking"));
    UAnimSequence* Run=Prepare(TEXT("Running"));
    UAnimSequence* Back=Prepare(TEXT("Walk_Backward"));
    UAnimSequence* Left=Prepare(TEXT("Idle_Turn_Left"));
    UAnimSequence* Right=Prepare(TEXT("Idle_Turn_Right"));
    // Split the provided jump at its actual root apex, not an invented airborne pose.
    auto ApexTime=[](UAnimSequence* Anim)
    {
        const FName Root=Anim->GetSkeleton()->GetReferenceSkeleton().GetBoneName(0);
        TArray<FTransform> Keys; Anim->GetDataModel()->GetBoneTrackTransforms(Root,Keys);
        int32 Apex=0; for (int32 I=1;I<Keys.Num();++I) if (Keys[I].GetLocation().Z>Keys[Apex].GetLocation().Z) Apex=I;
        return Anim->GetDataModel()->GetFrameRate().AsSeconds(FFrameTime(Apex));
    };
    UAnimSequence* JumpSource=Clips[TEXT("Regular_Jump")];
    UAnimSequence* BackSource=Clips[TEXT("Back_Jump")];
    const float Apex=FMath::Clamp(float(ApexTime(JumpSource)),.15f,float(JumpSource->GetPlayLength())-.15f);
    const float BackApex=FMath::Clamp(float(ApexTime(BackSource)),.1f,float(BackSource->GetPlayLength())-.1f);
    UAnimSequence* Jump=Clip(JumpSource,Destination/TEXT("Animations/A_JumpRise"),false,true,FMath::Max(0.f,Apex-.4f),Apex);
    UAnimSequence* JumpBack=Clip(BackSource,Destination/TEXT("Animations/A_BackJumpRise"),false,true,FMath::Max(0.f,BackApex-.35f),BackApex);
    UAnimSequence* Fall=Clip(JumpSource,Destination/TEXT("Animations/A_Airborne"),false,true,Apex,Apex+1.f/60.f);
    UAnimSequence* Land=Clip(JumpSource,Destination/TEXT("Animations/A_Land"),false,false,FMath::Max(Apex,float(JumpSource->GetPlayLength())-.38f),-1.f,true);
    auto* Blend=NewAsset<UBlendSpace>(Destination/TEXT("BS_Inmate_Directional2D"));
    Blend->SetSkeleton(Mesh->GetSkeleton());
    for (int32 I=0;I<2;++I)
    {
        FBlendParameter& P=const_cast<FBlendParameter&>(Blend->GetBlendParameter(I));
        P.DisplayName=I==0 ? TEXT("Forward speed cm/s") : TEXT("Right speed cm/s"); P.Min=-450; P.Max=450; P.GridNum=12;
        Blend->InterpolationParam[I].InterpolationTime=.07f;
    }
    Blend->TargetWeightInterpolationSpeedPerSec=8.f;
    Blend->AddSample(Idle,FVector::ZeroVector);
    for (float Radius:{220.f,450.f}) for (int32 I=0;I<8;++I)
    {
        const float Angle=I*45.f, Radians=FMath::DegreesToRadians(Angle);
        UAnimSequence* Anim=FMath::Cos(Radians)<-.5f ? Back : (Radius>300 ? Run : Walk);
        Blend->AddSample(Anim,FVector(Radius*FMath::Cos(Radians),Radius*FMath::Sin(Radians),0));
    }
    Blend->ValidateSampleData(); Blend->ResampleData(); Blend->PostEditChange(); Save(Blend);
    const FString BPPath=Destination/TEXT("ABP_Inmate_Advanced");
    UPackage* Package=CreatePackage(*BPPath);
    auto* BP=Cast<UAnimBlueprint>(FKismetEditorUtilities::CreateBlueprint(UGlistAnimInstance::StaticClass(),Package,*FPackageName::GetLongPackageAssetName(BPPath),BPTYPE_Normal,UAnimBlueprint::StaticClass(),UAnimBlueprintGeneratedClass::StaticClass()));
    check(BP); BP->TargetSkeleton=Mesh->GetSkeleton(); BP->SetPreviewMesh(Mesh); FAssetRegistryModule::AssetCreated(BP);
    TArray<UEdGraph*> AllGraphs; BP->GetAllGraphs(AllGraphs);
    UEdGraph* Graph=nullptr; for (UEdGraph* Candidate:AllGraphs) if (Candidate->GetFName()==TEXT("AnimGraph")) Graph=Candidate;
    check(Graph);
    UAnimGraphNode_Root* Root=nullptr;
    for (UEdGraphNode* N:Graph->Nodes) if (auto* R=Cast<UAnimGraphNode_Root>(N)) Root=R;
    check(Root);
    auto* Machine=Node<UAnimGraphNode_StateMachine>(Graph);
    UAnimationStateMachineGraph* SM=Machine->EditorStateMachineGraph;
    FBlueprintEditorUtils::RenameGraph(SM,TEXT("Movement"));
    auto* Ground=State(SM,TEXT("Grounded"));
    auto* TurnL=State(SM,TEXT("TurnLeft")); auto* TurnR=State(SM,TEXT("TurnRight"));
    auto* Rise=State(SM,TEXT("JumpRise")); auto* RiseBack=State(SM,TEXT("BackJumpRise"));
    auto* Falling=State(SM,TEXT("Falling")); auto* Landing=State(SM,TEXT("Landing"));
    for (UEdGraphNode* N:SM->Nodes) if (auto* Entry=Cast<UAnimStateEntryNode>(N)) SM->GetSchema()->TryCreateConnection(Entry->GetOutputPin(),Ground->GetInputPin());
    auto* Player=Node<UAnimGraphNode_BlendSpacePlayer>(Ground->BoundGraph,[&](auto* N){ N->SetAnimationAsset(Blend); });
    Expose(Player,TEXT("PlayRate"));
    Variable(Ground->BoundGraph,TEXT("ForwardSpeed"),Player,TEXT("X")); Variable(Ground->BoundGraph,TEXT("RightSpeed"),Player,TEXT("Y")); Variable(Ground->BoundGraph,TEXT("PlaybackRate"),Player,TEXT("PlayRate"));
    Connect(Player,TEXT("Pose"),Ground->GetResultNodeInsideState(),TEXT("Result"));
    Sequence(TurnL,Left,false); Sequence(TurnR,Right,false); Sequence(Rise,Jump,false); Sequence(RiseBack,JumpBack,false); Sequence(Falling,Fall,true); Sequence(Landing,Land,false);
    Transition(Ground,TurnL,TEXT("bTurnLeft")); Transition(Ground,TurnR,TEXT("bTurnRight"));
    Transition(TurnL,Ground,TEXT("bGround")); Transition(TurnR,Ground,TEXT("bGround")); Transition(TurnL,TurnR,TEXT("bTurnRight")); Transition(TurnR,TurnL,TEXT("bTurnLeft"));
    // Jump direction is decided at take-off by the native animation instance.
    for (UAnimStateNode* S:{Ground,TurnL,TurnR,Landing})
    {
        Transition(S,Rise,TEXT("bJumpForward"),.1f);
        Transition(S,RiseBack,TEXT("bJumpBackward"),.1f);
        Transition(S,Falling,TEXT("bFalling"),.12f);
    }
    Transition(Rise,Falling,TEXT("bFalling"),.12f); Transition(RiseBack,Falling,TEXT("bFalling"),.12f);
    Transition(Rise,Landing,TEXT("bLanding"),.1f); Transition(RiseBack,Landing,TEXT("bLanding"),.1f); Transition(Falling,Landing,TEXT("bLanding"),.1f);
    Transition(Landing,Ground,TEXT("bGround"),.18f);
    auto* ToCS=Node<UAnimGraphNode_LocalToComponentSpace>(Graph); Connect(Machine,TEXT("Pose"),ToCS,TEXT("LocalPose"));
    UEdGraphNode* Last=AddBoneControl(Graph,ToCS,TEXT("mixamorig_Hips"),TEXT("PelvisTranslation"),true);
    Last=AddBoneControl(Graph,Last,TEXT("mixamorig_Hips"),TEXT("PelvisRotation"));
    const FName Bones[]={TEXT("mixamorig_Spine"),TEXT("mixamorig_Spine1"),TEXT("mixamorig_Spine2"),TEXT("mixamorig_Neck"),TEXT("mixamorig_Head")};
    const FName Values[]={TEXT("SpineRotation"),TEXT("Spine1Rotation"),TEXT("Spine2Rotation"),TEXT("NeckRotation"),TEXT("HeadRotation")};
    for (int32 I=0;I<5;++I) Last=AddBoneControl(Graph,Last,Bones[I],Values[I]);
    auto* GroundFeet=Node<UAnimGraphNode_GlistGroundFeet>(Graph);
    Connect(Last,TEXT("ComponentPose"),GroundFeet,TEXT("ComponentPose")); Last=GroundFeet;
    auto* ToLocal=Node<UAnimGraphNode_ComponentToLocalSpace>(Graph); Connect(Last,TEXT("ComponentPose"),ToLocal,TEXT("ComponentPose")); Connect(ToLocal,TEXT("LocalPose"),Root,TEXT("Result"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);
    if (Log.NumErrors>0) return FString::Printf(TEXT("ERROR: animation blueprint compile: %d"),Log.NumErrors);
    const auto& Ref=Mesh->GetRefSkeleton();
    int32 FootIndex=Ref.FindBoneIndex(TEXT("mixamorig_LeftFoot"));
    FTransform ReferenceFoot=FTransform::Identity;
    while (FootIndex!=INDEX_NONE) { ReferenceFoot=ReferenceFoot*Ref.GetRefBonePose()[FootIndex]; FootIndex=Ref.GetParentIndex(FootIndex); }
    CastChecked<UGlistAnimInstance>(BP->GeneratedClass->GetDefaultObject())->SoleHeight=FMath::Clamp(float(ReferenceFoot.GetLocation().Z),2.f,18.f);
    Save(Mesh->GetSkeleton());
    Save(BP);
    const FString CharacterPath=Destination/TEXT("BP_Inmate_Advanced");
    auto* CharacterBP=FKismetEditorUtilities::CreateBlueprint(AGlistCharacter::StaticClass(),CreatePackage(*CharacterPath),*FPackageName::GetLongPackageAssetName(CharacterPath),BPTYPE_Normal,UBlueprint::StaticClass(),UBlueprintGeneratedClass::StaticClass());
    FKismetEditorUtilities::CompileBlueprint(CharacterBP);
    auto* Character=CastChecked<AGlistCharacter>(CharacterBP->GeneratedClass->GetDefaultObject());
    Character->GetMesh()->SetSkeletalMeshAsset(Mesh); Character->GetMesh()->SetAnimInstanceClass(BP->GeneratedClass); Save(CharacterBP);
    const FString ModePath=Destination/TEXT("BP_GlistGameMode_Advanced");
    auto* Mode=FKismetEditorUtilities::CreateBlueprint(AGlistCoopGameMode::StaticClass(),CreatePackage(*ModePath),*FPackageName::GetLongPackageAssetName(ModePath),BPTYPE_Normal,UBlueprint::StaticClass(),UBlueprintGeneratedClass::StaticClass());
    FKismetEditorUtilities::CompileBlueprint(Mode); CastChecked<AGameModeBase>(Mode->GeneratedClass->GetDefaultObject())->DefaultPawnClass=CharacterBP->GeneratedClass; Save(Mode);
    return FString::Printf(TEXT("SUCCESS: %d blend samples, 7 movement states, 2 leg IK chains; %s"),Blend->GetNumberOfBlendSamples(),*CharacterPath);
}

FString UGlistLocomotionBuilder::UpgradeFootPlacement(const FString& AnimBlueprintPath)
{
    auto* BP=LoadObject<UAnimBlueprint>(nullptr,*AnimBlueprintPath);
    if(!BP) return TEXT("ERROR: missing animation blueprint");
    TArray<UEdGraph*> Graphs; BP->GetAllGraphs(Graphs);
    UEdGraph* Graph=nullptr;
    for(auto* G:Graphs) if(G->GetFName()==TEXT("AnimGraph")) Graph=G;
    if(!Graph) return TEXT("ERROR: missing AnimGraph");
    UAnimGraphNode_ModifyBone* Head=nullptr;
    UAnimGraphNode_ComponentToLocalSpace* ToLocal=nullptr;
    TArray<UEdGraphNode*> Remove;
    for(UEdGraphNode* N:Graph->Nodes)
    {
        if(auto* M=Cast<UAnimGraphNode_ModifyBone>(N))
        {
            if(M->Node.BoneToModify.BoneName==TEXT("mixamorig_Head")) Head=M;
            if(M->Node.BoneToModify.BoneName==TEXT("mixamorig_LeftFoot") || M->Node.BoneToModify.BoneName==TEXT("mixamorig_RightFoot")) Remove.Add(N);
        }
        if(auto* L=Cast<UAnimGraphNode_ComponentToLocalSpace>(N)) ToLocal=L;
        if(Cast<UAnimGraphNode_TwoBoneIK>(N)||Cast<UAnimGraphNode_GlistGroundFeet>(N)) Remove.Add(N);
    }
    if(!Head||!ToLocal) return TEXT("ERROR: unexpected pose graph; no changes made");
    BP->Modify();
    for(auto* N:Remove) { N->BreakAllNodeLinks(); Graph->RemoveNode(N); }
    Pin(Head,TEXT("ComponentPose"),EGPD_Output)->BreakAllPinLinks();
    Pin(ToLocal,TEXT("ComponentPose"),EGPD_Input)->BreakAllPinLinks();
    auto* GroundFeet=Node<UAnimGraphNode_GlistGroundFeet>(Graph);
    Connect(Head,TEXT("ComponentPose"),GroundFeet,TEXT("ComponentPose"));
    Connect(GroundFeet,TEXT("ComponentPose"),ToLocal,TEXT("ComponentPose"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);
    if(Log.NumErrors) return FString::Printf(TEXT("ERROR: %d blueprint compile errors"),Log.NumErrors);
    Save(BP);
    return TEXT("SUCCESS: replaced solved-pose feedback with bounded current-pose terrain IK; character and world untouched");
}
