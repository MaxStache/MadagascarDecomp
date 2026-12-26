#include "precomp.h"
#include "opbehavior.h"
#include <new>

// FUNCTION: GAME 0x004318f0
Script::ScriptReference *Script::TFBType_Behavior(void)
{
    // GLOBAL: GAME 0x0061f748
    static OpBehavior s("behavior");
    return &s;
}

// FUNCTION: GAME 0x00431e30
Script::ScriptReference *Script::TFBType_NewBehavior(void)
{
    // GLOBAL: GAME 0x0061f788
    static OpBehavior s;
    return &s;
}

namespace Script
{
    // FUNCTION: GAME 0x004324e0
    OpBehavior *OpBehavior::CloneToArena(OpBehavior *src)
    {
        OpBehavior *r = new (tfb_opArena) OpBehavior(*src);
        tfb_opArena += sizeof(OpBehavior) / sizeof(int);

        return r;
    }

    // FUNCTION: GAME 0x00432540
    OpBehavior::OpBehavior(const OpBehavior &other)
        : OpBlock(other), m_name(((OpBehavior &)other).GetName()), m_startPC(other.m_startPC)
    {
    }

    // FUNCTION: GAME 0x0043e6f0 FOLDED
    int OpShutDown::GetKind()
    {
        return 0;
    }
    // FUNCTION: GAME 0x0043e6f0 FOLDED
    int OpStartup::GetKind()
    {
        return 0;
    }
    // FUNCTION: GAME 0x0043e6f0 FOLDED
    int OpPreScript::GetKind()
    {
        return 0;
    }

    // FUNCTION: GAME 0x00431940
    int OpShutDown::Execute()
    {
        return 0x431940; // TODO: placeholder, unique so ICF doesn't fold it
    }

    // FUNCTION: GAME 0x00432e60
    int OpStartup::Execute()
    {
        return 0x432e60; // TODO: placeholder, unique so ICF doesn't fold it
    }

    // FUNCTION: GAME 0x00432db0
    int OpPreScript::Execute()
    {
        return 0x432db0; // TODO: placeholder, unique so ICF doesn't fold it
    }
}
