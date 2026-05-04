from fastapi import APIRouter, Depends, HTTPException
from app.services.auth_service import get_current_active_user
from app.services.db import get_database
from bson.objectid import ObjectId

router = APIRouter()


@router.get("", summary="List user's conversations")
async def list_conversations(db=Depends(get_database), current_user=Depends(get_current_active_user)):
    username = current_user['username']
    docs = []
    cursor = db.conversations.find({'username': username}).sort('created_at', -1).limit(100)
    async for d in cursor:
        docs.append({
            'id': str(d.get('_id')),
            'question': d.get('question'),
            'answer': d.get('answer'),
            'department': d.get('department'),
            'created_at': d.get('created_at'),
        })
    return {'count': len(docs), 'conversations': docs}


@router.get("/{conv_id}", summary="Get one conversation by id")
async def get_conversation(conv_id: str, db=Depends(get_database), current_user=Depends(get_current_active_user)):
    try:
        oid = ObjectId(conv_id)
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid id')

    doc = await db.conversations.find_one({'_id': oid, 'username': current_user['username']})
    if not doc:
        raise HTTPException(status_code=404, detail='Conversation not found')

    # convert history items if stored as dicts
    history = doc.get('history', [])
    # no heavy transformation; pass through
    doc_out = {
        'id': str(doc.get('_id')),
        'question': doc.get('question'),
        'answer': doc.get('answer'),
        'department': doc.get('department'),
        'history': history,
        'created_at': doc.get('created_at'),
    }
    return doc_out
