#ifndef __OPBEHAVIOR__
#define __OPBEHAVIOR__

#include "opcode.h"

namespace Script
{
    // VTABLE: GAME 0x005ce520
    class OpBehavior : public OpBlock
    {
    public:
        OpBehavior() : m_name(NULL) {}
        OpBehavior(const char *name) : m_name(name) {}
        OpBehavior(const OpBehavior &other);

        // FUNCTION: GAME 0x0043ba80
        virtual const char *GetName() { return m_name; }

        // FUNCTION: GAME 0x00431840
        virtual const char *GetTypeName() { return "behavior"; }

        static OpBehavior *CloneToArena(OpBehavior *src);

    public:
        const char *m_name; // 0x08
        RwUInt32 m_startPC; // 0x0c
    };

    ScriptReference *TFBType_Behavior(void);
    ScriptReference *TFBType_NewBehavior(void);

    // VTABLE: GAME 0x005ce5bc
    class OpPreScript : public OpBehavior
    {
    public:
        OpPreScript(const char *n) : OpBehavior(n) {}

        // TODO: GAME 0x0043e6f0 FOLDED (returns 0)
        virtual int GetKind();

        // TODO: GAME 0x00432db0
        virtual int Execute();
    };

    // VTABLE: GAME 0x005ce604
    class OpStartup : public OpBehavior
    {
    public:
        OpStartup(const char *n) : OpBehavior(n) {}

        // TODO: GAME 0x0043e6f0 FOLDED (returns 0)
        virtual int GetKind();

        // TODO: GAME 0x00432e60
        virtual int Execute();
    };

    // VTABLE: GAME 0x005ce648
    class OpShutDown : public OpBehavior
    {
    public:
        OpShutDown(const char *n) : OpBehavior(n) {}

        // TODO: GAME 0x0043e6f0 FOLDED (returns 0)
        virtual int GetKind();

        // TODO: GAME 0x00431940
        virtual int Execute();
    };

    
}

#endif