from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Project, InterviewFile, TranscriptSegment
import uuid
import datetime

# Create tables if not exist
Base.metadata.create_all(bind=engine)

def seed_data():
    db: Session = SessionLocal()
    try:
        print("🌱 Seeding data...")

        # 1. Create Project
        project_name = "Demo: GenZ Skincare Habits"
        project = db.query(Project).filter(Project.name == project_name).first()
        if not project:
            project = Project(name=project_name)
            db.add(project)
            db.commit()
            db.refresh(project)
            print(f"Created Project: {project.name}")
        else:
            print(f"Project exists: {project.name}")

        # 2. Create Interview File
        file_name = "interview_hanoi_female_22.mp3"
        interview_file = db.query(InterviewFile).filter(InterviewFile.filename == file_name).first()
        if not interview_file:
            interview_file = InterviewFile(
                project_id=project.id,
                filename=file_name,
                file_path=f"uploads/{str(uuid.uuid4())}.mp3",
                status="done",
                created_at=datetime.datetime.utcnow(),
                summary="Cuộc phỏng vấn xoay quanh thói quen chăm sóc da của nữ sinh viên 22 tuổi tại Hà Nội. Đáp viên ưu tiên sản phẩm giá rẻ, mua online.",
                key_insights="- Mua sắm chủ yếu trên Shopee Video vì nhiều voucher.\n- Quan tâm đến thành phần tự nhiên (rau má, tràm trà).\n- Bị ảnh hưởng nhiều bởi KOLs trên TikTok.",
                sentiment_analysis="Tích cực khi nói về khuyến mãi, Tiêu cực khi nói về phí ship cao."
            )
            db.add(interview_file)
            db.commit()
            db.refresh(interview_file)
            print(f"Created File: {interview_file.filename}")

            # 3. Create Transcript Segments (Realistic Vietnamese Data)
            segments = [
                (0.0, 5.2, "Mod", "Chào bạn, cảm ơn bạn đã tham gia buổi phỏng vấn hôm nay. Bạn có thể giới thiệu sơ qua về bản thân được không?"),
                (5.5, 12.0, "Resp", "Dạ chào chị. Em tên là Linh, năm nay 22 tuổi, hiện đang là sinh viên năm cuối Đại học Thương Mại ạ."),
                (12.5, 18.0, "Mod", "Chào Linh. Chủ đề hôm nay là về skincare. Bình thường em hay mua mỹ phẩm chăm sóc da ở đâu nhỉ?"),
                (18.5, 28.0, "Resp", "Dạ em chủ yếu mua trên Shopee ạ. Kiểu dạo này Shopee Video nó hay có voucher giảm 50% nên em toàn canh live để mua thôi."),
                (28.5, 35.0, "Mod", "Ồ, mua online vậy em không sợ hàng fake sao? Em có check kỹ shop không?"),
                (35.5, 45.0, "Resp", "Có chứ chị. Em chỉ mua ở Shopee Mall hoặc mấy shop quốc tế thôi. Với lại em hay xem review trên TikTok nữa, ai khen nhiều mới dám mua."),
                (45.5, 52.0, "Mod", "Em thường chi khoảng bao nhiêu tiền cho skincare mỗi tháng?"),
                (52.5, 60.0, "Resp", "Chắc tầm 300 đến 500 nghìn thôi ạ. Em sinh viên nên cũng không dùng đồ high-end, toàn dùng Cosrx với Simple thôi."),
                (60.5, 68.0, "Mod", "Vậy tiêu chí quan trọng nhất khi em chọn một chai sữa rửa mặt mới là gì? Giá cả hay thương hiệu?"),
                (68.5, 78.0, "Resp", "Em nghĩ là thành phần ạ. Da em da dầu mụn nên em hay tìm mấy loại có tràm trà hay rau má. Giá thì dưới 200k là ổn ạ."),
                (78.5, 85.0, "Mod", "KOL nào trên mạng xã hội ảnh hưởng nhiều nhất đến quyết định mua hàng của em?"),
                (85.5, 95.0, "Resp", "Dạ chắc là chị Võ Hà Linh. Chị ấy review có tâm, khen chê rõ ràng nên em tin tưởng. Mấy bạn TikToker khác em xem cho vui thôi."),
                (95.5, 102.0, "Mod", "Cảm ơn Linh. Câu hỏi cuối nhé, em có định thay đổi chu trình skincare trong mùa hè tới không?"),
                (102.5, 110.0, "Resp", "Dạ có ạ. Hè nóng nên em định đổi sang kem dưỡng dạng gel cho thấm nhanh, với lại mua thêm kem chống nắng body nữa."),
                (110.5, 115.0, "Mod", "Ok, cảm ơn em rất nhiều vì những chia sẻ vừa rồi."),
            ]

            for start, end, spk, text in segments:
                seg = TranscriptSegment(
                    file_id=interview_file.id,
                    speaker_label=spk,
                    start_time=start,
                    end_time=end,
                    text_content=text,
                    is_edited=False
                )
                db.add(seg)
            
            db.commit()
            print(f"Inserted {len(segments)} transcript segments.")
        else:
            print(f"File exists: {interview_file.filename}")

        print("✅ Seeding completed!")

    except Exception as e:
        print(f"❌ Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
