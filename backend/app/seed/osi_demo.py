"""Pre-seeded Computer Networks: OSI Reference Model demo workspace."""

from datetime import datetime, timedelta, timezone

from app.ai.pipeline import process_graded_submission
from app.ai.provider import AIProvider, LocalFallbackAIProvider
from app.ai.rag import chunk_text, encode_embedding
from app.db.repository import QuirkoRepository
from app.engine.mastery import update_mastery
from app.engine.types import AttemptEvidence, ConceptMasteryRecord

OSI_DEMO_SPACE_ID = "space_osi_demo"

OSI_RAW_TEXT = """# The OSI Reference Model Overview
The Open Systems Interconnection (OSI) Reference Model partitions network communication into seven distinct abstraction layers, from Layer 7 at the top down to Layer 1 at the bottom: Application, Presentation, Session, Transport, Network, Data Link, and Physical. A classic top-down mnemonic for remembering all seven layers in order is "All People Seem To Need Data Processing." As data moves down the sender's stack, each layer adds its own control header (encapsulation); at the receiver, each layer strips and interprets its corresponding header (decapsulation).

# Layer 7: Application Layer
The Application Layer is the topmost layer closest to end-user software and provides network services directly to applications—not the graphical user interface itself. Core protocols include HTTP/HTTPS for web requests, DNS for domain-name resolution, SMTP/IMAP for email, and FTP/SFTP for file transfer. Analogy: the Application Layer is like a restaurant customer ordering from a menu in plain human terms, while the kitchen logistics happen below. Limitation: unlike a single diner, real applications often combine Layer 7 protocols with library-level formatting and session logic inside one codebase.

# Layer 6: Presentation Layer
The Presentation Layer acts as the data translator between application formats and network-ready byte streams. Its primary responsibilities are character encoding and syntax translation (such as UTF-8 or JSON/ASN.1 serialization), data compression (such as gzip or media codecs), and encryption/decryption formatting (such as TLS record framing). Analogy: a diplomatic translator who converts a speech into a shared language, compresses lengthy notes into shorthand, and seals sensitive pages in a locked pouch. Limitation: modern stacks like TCP/IP often fold TLS and compression directly into application libraries rather than running a standalone Layer 6 daemon.

# Layer 5: Session Layer
The Session Layer establishes, manages, coordinates, and gracefully terminates communication dialogs (sessions) between two hosts. It controls dialog modes (simplex, half-duplex, or full-duplex) and inserts synchronization checkpoints so long transfers can resume without restarting from byte zero. Examples include Remote Procedure Call (RPC) session management, NetBIOS sessions, and PPTP session control. Analogy: a conference-call moderator who opens the call, decides whose turn it is to speak, marks agenda checkpoints after each topic, and closes the meeting cleanly. Limitation: stateless web protocols such as HTTP/1.1 often manage session state via application cookies or tokens rather than a dedicated OSI Layer 5 protocol.

# Layer 4: Transport Layer
The Transport Layer provides end-to-end, process-to-process delivery between applications running on source and destination hosts using port numbers. It handles segmentation and reassembly of application data, multiplexing via ports, flow control, congestion control, and error recovery. TCP delivers reliable, ordered, connection-oriented byte streams via a three-way handshake and acknowledgments, whereas UDP sends lightweight, connectionless datagrams for low-latency traffic. Analogy: an apartment mailroom clerk who splits a bulky encyclopedia into numbered parcels, labels each with the exact apartment (port) number, and verifies every parcel arrives intact (TCP) or drops postcards without receipts (UDP). Limitation: the Transport Layer never chooses which highway routers packets traverse across the internet—that routing job belongs to the Network Layer below it.

# Layer 3: Network Layer
The Network Layer delivers packets across interconnected networks from source host to destination host using logical addressing (IPv4 and IPv6 addresses). Its primary responsibilities are logical addressing, routing path selection across multiple hops, packet forwarding, and TTL hop-limit management. Routers operate at Layer 3 using protocols such as IP, ICMP, OSPF, and BGP. Analogy: the national highway postal sorting network that reads a city ZIP code (IP address) at each regional hub (router) and picks the best interstate route from city to city. Limitation: standard IP routing is best-effort and stateless per packet; it does not track application port numbers or guarantee reliable ordered retransmission, which belong to the Transport Layer.

# Layer 2: Data Link Layer
The Data Link Layer handles reliable node-to-node transfer of frames across a single physical link between directly connected devices. It encapsulates Network Layer packets into frames, uses hardware MAC addresses for local delivery, arbitrates shared media access (such as CSMA/CD or Wi-Fi 802.11), and detects link-level bit errors with a Frame Check Sequence (CRC). Switches and bridges forward traffic at Layer 2, alongside protocols like Ethernet (802.3), Wi-Fi (802.11), and PPP. Analogy: a local bike courier carrying an envelope along one street segment using house numbers (MAC addresses), checking the wax seal (CRC) at the next corner before handing the envelope to the regional hub. Limitation: MAC addresses only work within a single local broadcast domain and cannot route packets across different networks like IP addresses do.

# Layer 1: Physical Layer
The Physical Layer transmits and receives raw unstructured bitstreams (0s and 1s) over a physical medium. It defines electrical voltage levels, optical light pulses, radio-frequency modulation, bit timing/synchronization, physical connectors, and cable specifications such as Cat6 twisted pair, single-mode fiber, and 802.11 radio channels. Devices such as repeaters, hubs, and transceivers operate at Layer 1 without inspecting MAC or IP headers. Analogy: flashing a flashlight or tapping Morse code down a copper wire—sending raw physical pulses without knowing what message they spell. Limitation: the Physical Layer has no concept of frames, addresses, or error recovery; it only moves raw signals from one interface to the next."""


def seed_osi_demo_space(
    repo: QuirkoRepository,
    ai: AIProvider,
    *,
    reset: bool = False,
) -> dict:
    """Idempotently create and populate the OSI Reference Model hackathon demo space."""
    existing = repo.get_space(OSI_DEMO_SPACE_ID)
    if existing and not reset:
        return {
            "space": existing,
            "outline": repo.get_outline(OSI_DEMO_SPACE_ID),
        }
    if existing and reset:
        repo.delete_space(OSI_DEMO_SPACE_ID)

    space = repo.create_space(
        space_id=OSI_DEMO_SPACE_ID,
        title="Understanding the OSI Reference Model",
        subject="Computer Networks",
        preferred_theme="comedy_absurd",
        complexity_level="balanced",
    )
    space_id = space["id"]

    raw_chunks = chunk_text(OSI_RAW_TEXT)
    chunk_texts = [f"{h or ''}\n{c}".strip() for h, c in raw_chunks]
    embeddings = ai.embed_texts(chunk_texts) if chunk_texts else []
    packed = [
        (h, c, encode_embedding(embeddings[i] if i < len(embeddings) else None))
        for i, (h, c) in enumerate(raw_chunks)
    ]
    repo.save_material_with_chunks(
        space_id=space_id,
        title="Chapter 1: The OSI Reference Model — Seven Layers of Network Communication",
        source_type="manual_text",
        raw_text=OSI_RAW_TEXT,
        chunks=packed,
    )
    saved_chunks = repo.get_space_chunks(space_id)
    chunk_by_heading = {(c.heading or ""): c for c in saved_chunks}

    app_id = "con_osi_application"
    pres_id = "con_osi_presentation"
    sess_id = "con_osi_session"
    trans_id = "con_osi_transport"
    net_id = "con_osi_network"
    link_id = "con_osi_datalink"
    phys_id = "con_osi_physical"

    concepts = [
        {
            "id": app_id,
            "chapter_title": "Upper Layers (Host & Data)",
            "name": "Application Layer",
            "summary": (
                "Layer 7 provides network services directly to user applications using protocols "
                "like HTTP, DNS, SMTP, and FTP, separate from the end-user GUI itself."
            ),
            "concept_type": "ordered_list",
            "difficulty_prior": 3.5,
        },
        {
            "id": pres_id,
            "chapter_title": "Upper Layers (Host & Data)",
            "name": "Presentation Layer",
            "summary": (
                "Layer 6 handles data syntax translation, character encoding (UTF-8), compression "
                "(gzip), and encryption/decryption formatting (TLS record representation)."
            ),
            "concept_type": "procedure",
            "difficulty_prior": 4.5,
        },
        {
            "id": sess_id,
            "chapter_title": "Upper Layers (Host & Data)",
            "name": "Session Layer",
            "summary": (
                "Layer 5 establishes, synchronizes with checkpoints, manages duplex dialogs, and "
                "terminates communication sessions between applications (e.g., RPC, NetBIOS)."
            ),
            "concept_type": "procedure",
            "difficulty_prior": 5.0,
        },
        {
            "id": trans_id,
            "chapter_title": "End-to-End & Routing",
            "name": "Transport Layer",
            "summary": (
                "Layer 4 provides end-to-end process-to-process delivery using port numbers, "
                "segmentation, flow control, and reliable TCP streams or connectionless UDP datagrams."
            ),
            "concept_type": "comparative",
            "difficulty_prior": 6.5,
        },
        {
            "id": net_id,
            "chapter_title": "End-to-End & Routing",
            "name": "Network Layer",
            "summary": (
                "Layer 3 handles logical IP addressing, packet forwarding, and routing across "
                "interconnected networks via routers (IPv4, IPv6, ICMP, OSPF, BGP)."
            ),
            "concept_type": "comparative",
            "difficulty_prior": 6.5,
        },
        {
            "id": link_id,
            "chapter_title": "Local Link & Media",
            "name": "Data Link Layer",
            "summary": (
                "Layer 2 transfers frames node-to-node across a single physical link using hardware "
                "MAC addresses, switches, media access control, and CRC error detection (Ethernet, Wi-Fi 802.11)."
            ),
            "concept_type": "abstract_mechanism",
            "difficulty_prior": 5.5,
        },
        {
            "id": phys_id,
            "chapter_title": "Local Link & Media",
            "name": "Physical Layer",
            "summary": (
                "Layer 1 transmits raw unstructured bitstreams (0s and 1s) as electrical voltages, "
                "optical light pulses, or RF signals across cables, fiber, hubs, and wireless channels."
            ),
            "concept_type": "abstract_mechanism",
            "difficulty_prior": 3.5,
        },
    ]

    # Bottom-up encapsulation dependency DAG + common layer confusions
    edges = [
        {"source_concept_id": phys_id, "target_concept_id": link_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": link_id, "target_concept_id": net_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": net_id, "target_concept_id": trans_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": trans_id, "target_concept_id": sess_id, "edge_type": "prerequisite", "weight": 0.90},
        {"source_concept_id": sess_id, "target_concept_id": pres_id, "edge_type": "prerequisite", "weight": 0.90},
        {"source_concept_id": pres_id, "target_concept_id": app_id, "edge_type": "prerequisite", "weight": 0.90},
        {"source_concept_id": net_id, "target_concept_id": trans_id, "edge_type": "often_confused_with", "weight": 0.95},
        {"source_concept_id": net_id, "target_concept_id": link_id, "edge_type": "often_confused_with", "weight": 0.78},
        {"source_concept_id": sess_id, "target_concept_id": trans_id, "edge_type": "related", "weight": 0.70},
        {"source_concept_id": pres_id, "target_concept_id": app_id, "edge_type": "related", "weight": 0.75},
    ]

    repo.replace_space_outline(
        space_id=space_id,
        chapters=[
            "Upper Layers (Host & Data)",
            "End-to-End & Routing",
            "Local Link & Media",
        ],
        concepts=concepts,
        edges=edges,
    )

    # Pre-seed rich grounded artifacts across OSI layers demonstrating Quirko's techniques
    _seed_osi_artifacts(
        repo=repo,
        chunk_by_heading=chunk_by_heading,
        fallback_chunk=saved_chunks[0] if saved_chunks else None,
        ids={
            "app": app_id,
            "pres": pres_id,
            "trans": trans_id,
            "net": net_id,
            "phys": phys_id,
        },
    )

    # Seed baseline mastery on Layer 1 (Physical) and Layer 2 (Data Link) so Network Layer prereqs are retained
    _seed_retained_concept(
        repo=repo,
        space_id=space_id,
        concept_id=phys_id,
        technique="analogy",
        prompt="What is the primary responsibility of the Physical Layer (Layer 1)?",
        correct_answer="It transmits raw bitstreams (0s and 1s) as electrical, optical, or radio signals over physical media.",
        rubric_points=["raw", "bitstreams", "signals", "media"],
    )
    _seed_retained_concept(
        repo=repo,
        space_id=space_id,
        concept_id=link_id,
        technique="comparison_table",
        prompt="How does the Data Link Layer (Layer 2) deliver frames across a local link?",
        correct_answer="It frames packets for node-to-node delivery using MAC addresses, switches, and CRC error detection.",
        rubric_points=["frames", "mac", "node-to-node", "crc"],
    )

    # Seed Layer 7 (Application) as 'learning' with Mnemonic pass
    _seed_learning_concept(
        repo=repo,
        space_id=space_id,
        concept_id=app_id,
        technique="mnemonic",
        prompt="Name the top-down OSI layers in order using 'All People Seem To Need Data Processing' and state what Layer 7 provides.",
        correct_answer=(
            "Application, Presentation, Session, Transport, Network, Data Link, Physical; "
            "the Application Layer provides network services like HTTP and DNS to user software."
        ),
        rubric_points=["application", "http", "dns", "services"],
    )

    # Seed Layer 6 (Presentation) as due for FSRS revision ('needs_revision')
    _seed_due_revision_concept(
        repo=repo,
        space_id=space_id,
        concept_id=pres_id,
        technique="analogy",
        prompt="Which transformations belong to the Presentation Layer (Layer 6)?",
        correct_answer="Character encoding translation (UTF-8), compression (gzip), and encryption formatting.",
        rubric_points=["encoding", "compression", "encryption"],
    )

    # Trigger a genuine Learning Debugger intervention on Network Layer vs Transport Layer
    # using the real grading & diagnosis pipeline (with deterministic local provider during seeding).
    seed_ai = LocalFallbackAIProvider()
    net_concept = repo.get_concept(net_id)
    trans_concept = repo.get_concept(trans_id)
    if net_concept and trans_concept:
        # Initial baseline pass on Network Layer before the Layer 3 vs Layer 4 confusion occurs
        q_intro = repo.save_question(
            concept_id=net_id,
            question_type="short_answer",
            prompt="Which device and address type operate at the Network Layer (Layer 3)?",
            options=None,
            rubric={"key_points": ["router", "ip", "addressing", "packet"]},
            is_unassisted=True,
        )
        process_graded_submission(
            repo=repo,
            ai=seed_ai,
            question=q_intro,
            answer_text="Routers forward packets using logical IP addressing at Layer 3.",
            confidence="medium",
            technique_used_before="analogy",
        )

        q_mcq = repo.save_question(
            concept_id=net_id,
            question_type="mcq",
            prompt="Which statement accurately describes the Network Layer (Layer 3)?",
            options=[
                net_concept["summary"],
                trans_concept["summary"],
                "Transmits raw electrical voltages and optical pulses across Cat6 copper cables.",
                "Inserts dialog synchronization checkpoints and manages duplex session turns.",
            ],
            rubric={
                "correct_option": net_concept["summary"],
                "key_points": ["logical", "ip", "routing", "packets", "routers"],
                "distractor_concepts": {trans_concept["summary"]: trans_id},
            },
            is_unassisted=True,
        )
        process_graded_submission(
            repo=repo,
            ai=seed_ai,
            question=q_mcq,
            answer_text=trans_concept["summary"],
            confidence="low",
            technique_used_before="absurd_story",
        )

        q_short = repo.save_question(
            concept_id=net_id,
            question_type="short_answer",
            prompt="Explain how the Network Layer delivers data across the internet.",
            options=None,
            rubric={
                "key_points": ["ip", "logical", "addressing", "routing", "packets", "routers"],
                "concept_name": "Network Layer",
                "confused_with_id": trans_id,
                "confused_with_name": "Transport Layer",
                "confused_keywords": ["port", "tcp", "udp", "segmentation", "process-to-process", "flow"],
            },
            is_unassisted=True,
        )
        process_graded_submission(
            repo=repo,
            ai=seed_ai,
            question=q_short,
            answer_text=(
                "The Network Layer uses TCP port numbers, segmentation, and flow control to "
                "guarantee reliable process-to-process delivery."
            ),
            confidence="high",
            technique_used_before="absurd_story",
        )

    return {
        "space": repo.get_space(space_id),
        "outline": repo.get_outline(space_id),
    }


def _seed_osi_artifacts(
    *,
    repo: QuirkoRepository,
    chunk_by_heading: dict[str, object],
    fallback_chunk: object | None,
    ids: dict[str, str],
) -> None:
    def fact_for(heading_prefix: str, fallback_statement: str) -> list[dict]:
        for h, ch in chunk_by_heading.items():
            if heading_prefix.lower() in h.lower():
                return [
                    {
                        "statement": ch.content[:220].strip(),
                        "chunk_id": ch.chunk_id,
                        "quote_span": ch.content[:120].strip(),
                        "origin": "uploaded_source",
                    }
                ]
        if fallback_chunk is not None:
            return [
                {
                    "statement": fallback_chunk.content[:220].strip(),
                    "chunk_id": fallback_chunk.chunk_id,
                    "quote_span": fallback_chunk.content[:120].strip(),
                    "origin": "uploaded_source",
                }
            ]
        return [
            {
                "statement": fallback_statement,
                "chunk_id": "summary",
                "quote_span": fallback_statement[:110],
                "origin": "general_knowledge",
            }
        ]

    repo.save_artifact(
        concept_id=ids["app"],
        technique="mnemonic",
        theme="comedy_absurd",
        complexity="balanced",
        validation_status="verified",
        payload={
            "title": "All People Seem To Need Data Processing — 7-Layer OSI Mnemonic",
            "technique": "mnemonic",
            "theme": "comedy_absurd",
            "source_facts": fact_for(
                "Overview",
                "The OSI model has seven layers: Application, Presentation, Session, Transport, Network, Data Link, Physical.",
            ),
            "creative_content": (
                "Top-down anchor from Layer 7 to Layer 1:\n"
                "All (Application) · People (Presentation) · Seem (Session) · To (Transport) · "
                "Need (Network) · Data (Data Link) · Processing (Physical).\n\n"
                "Layer 7 sits at the very top—exposing network protocols like HTTP, DNS, and SMTP to "
                "user software while leaving transport ports and routing to the layers below."
            ),
            "comparison_rows": [],
            "concept_mapping": [
                {"creative_element": "All (L7)", "technical_term": "Application Layer (HTTP, DNS, SMTP)"},
                {"creative_element": "People (L6)", "technical_term": "Presentation Layer (Encoding, TLS, gzip)"},
                {"creative_element": "Seem (L5)", "technical_term": "Session Layer (Dialog & Checkpoints)"},
                {"creative_element": "To (L4)", "technical_term": "Transport Layer (TCP/UDP, Ports)"},
                {"creative_element": "Need (L3)", "technical_term": "Network Layer (IP Addressing & Routing)"},
                {"creative_element": "Data (L2)", "technical_term": "Data Link Layer (MAC Frames, Switches)"},
                {"creative_element": "Processing (L1)", "technical_term": "Physical Layer (Bits & Signals)"},
            ],
            "analogy_limitations": (
                "A mnemonic locks in the 7-layer sequence, but does not explain encapsulation headers "
                "or how real-world TCP/IP combines Layers 5–7 inside application libraries."
            ),
            "confidence_note": None,
        },
    )

    repo.save_artifact(
        concept_id=ids["trans"],
        technique="absurd_story",
        theme="comedy_absurd",
        complexity="balanced",
        validation_status="verified",
        payload={
            "title": "The Chaotic Intercontinental Pizza-Drone Relay (All 7 OSI Layers)",
            "technique": "absurd_story",
            "theme": "comedy_absurd",
            "source_facts": fact_for(
                "Layer 4: Transport",
                "Transport Layer provides process-to-process delivery via ports, segmentation, and TCP/UDP.",
            ),
            "creative_content": (
                "1. Application: A hungry CEO taps 'Order Extra-Weird Anchovy Pizza' into the menu API.\n"
                "2. Presentation: A dramatic translator turns the order into compressed, encrypted UTF-8 origami.\n"
                "3. Session: A call-center referee opens a tab, drops checkpoint sticky notes every minute, and keeps both sides taking turns.\n"
                "4. Transport (our star!): A neurotic shipping clerk slices the feast into numbered crates, stamps exact kitchen-station port numbers on every box, and demands signed receipts (TCP)—unless it's hot soup tossed by catapult without receipts (UDP).\n"
                "5. Network: Highway GPS dispatchers read city ZIP codes (IP addresses) to route trucks across cities.\n"
                "6. Data Link: Local bike couriers read street-corner house numbers (MACs) for one hop and inspect CRC wax seals.\n"
                "7. Physical: Flashlight runners blink raw 0s and 1s down copper tunnels."
            ),
            "comparison_rows": [],
            "concept_mapping": [
                {"creative_element": "Numbered crates + kitchen port stamp", "technical_term": "TCP/UDP Segmentation & Port Multiplexing"},
                {"creative_element": "Signed receipts vs catapult toss", "technical_term": "Reliable TCP vs Connectionless UDP"},
                {"creative_element": "Highway GPS ZIP dispatcher", "technical_term": "Network Layer IP Routing (Layer 3)"},
                {"creative_element": "One-block bike courier + wax seal", "technical_term": "Data Link MAC Framing & CRC (Layer 2)"},
            ],
            "analogy_limitations": (
                "Unlike physical pizza boxes, OSI encapsulation wraps each layer's payload inside the "
                "lower layer's header (and trailer at Layer 2), and UDP still includes port numbers and optional checksums."
            ),
            "confidence_note": None,
        },
    )

    repo.save_artifact(
        concept_id=ids["pres"],
        technique="analogy",
        theme="comedy_absurd",
        complexity="balanced",
        validation_status="verified",
        payload={
            "title": "Presentation Layer — The Diplomatic Translator & Vault Pouch",
            "technique": "analogy",
            "theme": "comedy_absurd",
            "source_facts": fact_for(
                "Layer 6: Presentation",
                "Presentation Layer manages syntax translation, character encoding, compression, and encryption formatting.",
            ),
            "creative_content": (
                "Picture a diplomatic interpreter at an international summit: she converts every speech "
                "into a mutually agreed alphabet (UTF-8 encoding), shrinks 50-page binders into pocket cards "
                "(compression), and locks confidential drafts inside a tamper-proof cipher pouch (encryption formatting)."
            ),
            "comparison_rows": [],
            "concept_mapping": [
                {"creative_element": "Agreed summit alphabet", "technical_term": "Character Encoding & Serialization"},
                {"creative_element": "Shrunk pocket cards", "technical_term": "Data Compression (gzip / codecs)"},
                {"creative_element": "Locked cipher pouch", "technical_term": "Encryption / Decryption Formatting"},
            ],
            "analogy_limitations": (
                "In modern TCP/IP software, TLS encryption and JSON/UTF-8 formatting are usually "
                "implemented inside application libraries rather than as an isolated OS layer."
            ),
            "confidence_note": None,
        },
    )

    repo.save_artifact(
        concept_id=ids["net"],
        technique="analogy",
        theme="comedy_absurd",
        complexity="balanced",
        validation_status="verified",
        payload={
            "title": "Network Layer — The Highway Postal ZIP-Code Router",
            "technique": "analogy",
            "theme": "comedy_absurd",
            "source_facts": fact_for(
                "Layer 3: Network",
                "Network Layer performs logical IP addressing and packet routing across networks.",
            ),
            "creative_content": (
                "Think of the Network Layer as regional post-office sorting hubs reading city ZIP codes "
                "(IP addresses) on envelopes. At each highway junction (router), hubs pick the best "
                "next road toward the destination city—even if envelopes take different highways."
            ),
            "comparison_rows": [],
            "concept_mapping": [
                {"creative_element": "City ZIP code", "technical_term": "Logical IPv4 / IPv6 Address"},
                {"creative_element": "Regional highway sorting hub", "technical_term": "Layer 3 Router (OSPF / BGP)"},
            ],
            "analogy_limitations": (
                "IP routing is best-effort per packet and ignores apartment/process port numbers—reliable "
                "retransmission and port multiplexing are Transport Layer responsibilities."
            ),
            "confidence_note": None,
        },
    )

    repo.save_artifact(
        concept_id=ids["phys"],
        technique="analogy",
        theme="comedy_absurd",
        complexity="balanced",
        validation_status="verified",
        payload={
            "title": "Physical Layer — Morse Flashlights & Copper Pulses",
            "technique": "analogy",
            "theme": "comedy_absurd",
            "source_facts": fact_for(
                "Layer 1: Physical",
                "Physical Layer transmits raw bits as electrical voltages, light pulses, or RF waves.",
            ),
            "creative_content": (
                "The Physical Layer is just the flashlight blinkers, glass fiber laser, or copper wire "
                "voltage flips carrying 0s and 1s—it never reads what words the blinks form."
            ),
            "comparison_rows": [],
            "concept_mapping": [
                {"creative_element": "Light blinks / voltage flips", "technical_term": "Raw Bitstream Signaling (0s and 1s)"},
                {"creative_element": "Flashlight lens & cable", "technical_term": "Fiber, Cat6 Copper & RF Media"},
            ],
            "analogy_limitations": (
                "Real Physical Layer modulation (like QAM or Manchester encoding) encodes multiple bits "
                "per symbol and enforces strict clock synchronization."
            ),
            "confidence_note": None,
        },
    )


def _seed_retained_concept(
    *,
    repo: QuirkoRepository,
    space_id: str,
    concept_id: str,
    technique: str,
    prompt: str,
    correct_answer: str,
    rubric_points: list[str],
) -> None:
    rec = ConceptMasteryRecord(concept_id=concept_id)
    for idx in range(2):
        q = repo.save_question(
            concept_id=concept_id,
            question_type="short_answer",
            prompt=prompt,
            options=None,
            rubric={"key_points": rubric_points},
            is_unassisted=True,
        )
        attempt = AttemptEvidence(
            response_id=f"seed_{concept_id}_{idx}",
            concept_id=concept_id,
            question_type="short_answer",
            is_correct=True,
            score=0.93,
            confidence="high",
            is_unassisted=True,
            technique_used_before=technique,  # type: ignore[arg-type]
        )
        rec = update_mastery(rec, attempt)
        repo.save_response(
            response_id=attempt.response_id,
            question_id=q["id"],
            concept_id=concept_id,
            technique_used_before=technique,
            answer_text=correct_answer,
            confidence="high",
            is_correct=True,
            score=0.93,
            error_category="none",
            confused_with_concept_id=None,
            feedback={"feedback_summary": "Accurate unassisted recall."},
        )
        repo.record_technique_outcome(
            space_id=space_id,
            technique=technique,
            attempted=True,
            passed=True,
        )
    repo.save_mastery(rec)


def _seed_learning_concept(
    *,
    repo: QuirkoRepository,
    space_id: str,
    concept_id: str,
    technique: str,
    prompt: str,
    correct_answer: str,
    rubric_points: list[str],
) -> None:
    q = repo.save_question(
        concept_id=concept_id,
        question_type="short_answer",
        prompt=prompt,
        options=None,
        rubric={"key_points": rubric_points},
        is_unassisted=True,
    )
    attempt = AttemptEvidence(
        response_id=f"seed_{concept_id}_0",
        concept_id=concept_id,
        question_type="short_answer",
        is_correct=True,
        score=0.88,
        confidence="high",
        is_unassisted=True,
        technique_used_before=technique,  # type: ignore[arg-type]
    )
    rec = update_mastery(ConceptMasteryRecord(concept_id=concept_id), attempt)
    repo.save_response(
        response_id=attempt.response_id,
        question_id=q["id"],
        concept_id=concept_id,
        technique_used_before=technique,
        answer_text=correct_answer,
        confidence="high",
        is_correct=True,
        score=0.88,
        error_category="none",
        confused_with_concept_id=None,
        feedback={"feedback_summary": "Strong recall of Layer 7 responsibilities and OSI order."},
    )
    repo.record_technique_outcome(
        space_id=space_id,
        technique=technique,
        attempted=True,
        passed=True,
    )
    repo.save_mastery(rec)


def _seed_due_revision_concept(
    *,
    repo: QuirkoRepository,
    space_id: str,
    concept_id: str,
    technique: str,
    prompt: str,
    correct_answer: str,
    rubric_points: list[str],
) -> None:
    now = datetime.now(timezone.utc)
    q = repo.save_question(
        concept_id=concept_id,
        question_type="short_answer",
        prompt=prompt,
        options=None,
        rubric={"key_points": rubric_points},
        is_unassisted=True,
    )
    attempt = AttemptEvidence(
        response_id=f"seed_{concept_id}_0",
        concept_id=concept_id,
        question_type="short_answer",
        is_correct=True,
        score=0.78,
        confidence="medium",
        is_unassisted=True,
        technique_used_before=technique,  # type: ignore[arg-type]
    )
    rec = update_mastery(
        ConceptMasteryRecord(concept_id=concept_id),
        attempt,
        now=now - timedelta(days=5),
    )
    # Schedule slightly in the past so FSRS surfaces Layer 6 in Upcoming Revisions
    rec.next_review_at = now - timedelta(hours=6)
    rec.state = "needs_revision"
    repo.save_response(
        response_id=attempt.response_id,
        question_id=q["id"],
        concept_id=concept_id,
        technique_used_before=technique,
        answer_text=correct_answer,
        confidence="medium",
        is_correct=True,
        score=0.78,
        error_category="none",
        confused_with_concept_id=None,
        feedback={"feedback_summary": "Solid recall; due for spaced-repetition check."},
    )
    repo.record_technique_outcome(
        space_id=space_id,
        technique=technique,
        attempted=True,
        passed=True,
    )
    repo.save_mastery(rec)
